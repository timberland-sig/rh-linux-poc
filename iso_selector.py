#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0+

import html.parser
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from blessed import Terminal


# Default matcher: a full installer image, not a network/boot-only one
DVD_REQUIRE = ("dvd",)
DVD_REJECT = ("boot", "netinst")


# Force IPv4 to avoid slow IPv6 fallback (Python lacks Happy Eyeballs)
_orig_getaddrinfo = socket.getaddrinfo
def _getaddrinfo_ipv4only(*args, **kwargs):
    args = list(args)
    args[2] = socket.AF_INET
    return _orig_getaddrinfo(*args, **kwargs)
socket.getaddrinfo = _getaddrinfo_ipv4only


class _LinkParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for attr, val in attrs:
                if attr == "href" and val:
                    self.links.append(val)


def _download(url, dest, update_interval=0.5):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        total = resp.headers.get("Content-Length")
        total = int(total) if total else None
        downloaded = 0
        chunk_size = 2**20
        last_update = 0.0
        with open(dest, "wb") as f:
            while True:
                chunk = resp.read(chunk_size)
                if len(chunk) == 0:
                    break
                f.write(chunk)
                downloaded += len(chunk)

                now = time.monotonic()
                if not (now - last_update >= update_interval or (total is not None and downloaded == total)):
                    continue
                last_update = now

                # Progress bar update
                if total is not None:
                    pct = downloaded * 100 // total
                    bar = "#" * (pct // 2) + "-" * (50 - pct // 2)
                    print(f"\r  [{bar}] {pct}% ({downloaded // chunk_size}/{total // chunk_size} MB)", end="", flush=True)
                else:
                    print(f"\r  {downloaded // chunk_size} MB downloaded", end="", flush=True)
    print()


def _fetch_links(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        effective_url = resp.url
        body = resp.read().decode("utf-8", errors="replace")
    parser = _LinkParser()
    parser.feed(body)
    return parser.links, effective_url


def _find_iso(base_url, require=DVD_REQUIRE, reject=DVD_REJECT):
    """Pick the newest .iso of a directory listing whose name contains every
    word of `require` and none of `reject` (matched case insensitively).
    """
    links, effective_url = _fetch_links(base_url)
    candidates = []
    for link in links:
        if not link.endswith(".iso"):
            continue
        low = link.lower()
        if any(word in low for word in reject):
            continue
        if not all(word in low for word in require):
            continue
        candidates.append(link)
    if len(candidates) == 0:
        return None
    candidates.sort()
    best = candidates[-1]
    # Handles "name.iso", "./name.iso", "/path/name.iso" and absolute URLs
    if not effective_url.endswith("/"):
        effective_url += "/"
    return urllib.parse.urljoin(effective_url, best)


def _resolve_from_urls(urls, require=DVD_REQUIRE, reject=DVD_REJECT):
    errors = []
    for url in urls:
        try:
            result = _find_iso(url, require, reject)
            if result:
                return result
        except (urllib.error.HTTPError, urllib.error.URLError, OSError) as e:
            errors.append(f"  {url}: {e}")
    detail = "\n".join(errors)
    raise RuntimeError(f"No installer ISO found. Tried:\n{detail}")


def _resolve_direct(env_var, require=DVD_REQUIRE, reject=DVD_REJECT):
    urls = os.environ.get(env_var, "").split()
    if len(urls) == 0:
        raise RuntimeError(f"No mirror URLs configured (${env_var} is empty, check defaults.sh)")
    return _resolve_from_urls(urls, require, reject)


def _fedora_iso_urls(base, version):
    return [
        f"{base}releases/{version}/Server/x86_64/iso/",
        f"{base}development/{version}/Server/x86_64/iso/",
    ]


def _fedora_latest_version(base):
    links, _ = _fetch_links(f"{base}releases/")
    versions = []
    for link in links:
        m = re.match(r"^(?:\./)?(\d+)/?$", link)
        if m:
            versions.append(int(m.group(1)))
    if len(versions) == 0:
        print(links)
        raise RuntimeError(f"No Fedora releases found at {base}releases/")
    return max(versions)


def _resolve_fedora(version=None):
    base = os.environ.get("MIRROR_FEDORA", "").strip()
    if len(base) == 0:
        raise RuntimeError("No mirror URL configured ($MIRROR_FEDORA is empty, check defaults.sh)")
    if not base.endswith("/"):
        base += "/"
    if version is None:
        version = _fedora_latest_version(base)
    return _resolve_from_urls(_fedora_iso_urls(base, version))


def _resolve_opensuse():
    # Leap 16 offers Leap-<ver>-{offline,online}-installer-<arch>.install.iso.
    # Only the offline one carries the packages; the -BuildNN.N- names are
    # snapshots of the very same image.
    return _resolve_direct("MIRROR_OPENSUSE",
                           require=("offline-installer", "x86_64"),
                           reject=("build",))


def _resolve_ubuntu():
    # The release directory also holds desktop and pre-release images
    return _resolve_direct("MIRROR_UBUNTU",
                           require=("live-server", "amd64"),
                           reject=("beta", "-rc-"))


# Sentinel resolver: pick an already downloaded ISO from the local ISO/ directory
LOCAL = "local"

# label, resolver, enable the Copr repo, use the ISO as-is. The last one turns
# off Kickstart injection, needed for everything Anaconda does not install.
CHOICES = [
    ("CentOS Stream 10",           lambda: _resolve_direct("MIRROR_CENTOS"), False, False),
    ("Fedora (latest)",            lambda: _resolve_fedora(),                False, False),
    ("Fedora (latest) + Copr",     lambda: _resolve_fedora(),                True,  False),
    ("Fedora 44",                  lambda: _resolve_fedora(44),              False, False),
    ("Fedora 44 + Copr",           lambda: _resolve_fedora(44),              True,  False),
    ("Fedora 43",                  lambda: _resolve_fedora(43),              False, False),
    ("openSUSE Leap 16.1",         _resolve_opensuse,                        False, True),
    ("Ubuntu 26.10",               _resolve_ubuntu,                          False, True),
    ("Custom ISO download link",   None,                                     False, True),
    ("Local ISO file",             LOCAL,                                    False, True),
]


def _tui_select(title, labels):
    term = Terminal()
    selected = 0
    total_lines = 1 + len(labels) + 1

    def draw(first):
        if not first:
            print(f"\r{term.move_up(total_lines - 1)}", end="")
        print(f"  {term.cyan_bold}?{term.normal} {term.bold}{title}{term.normal}{term.clear_eol}")
        for i, label in enumerate(labels):
            if i == selected:
                print(f"  {term.cyan_bold}> {label}{term.normal}{term.clear_eol}")
            else:
                print(f"    {label}{term.clear_eol}")
        print(f"  {term.dim}Arrow keys to navigate, Enter to select, q to quit{term.normal}{term.clear_eol}", end="", flush=True)

    print(term.hide_cursor, end="", flush=True)
    try:
        draw(first=True)
        with term.cbreak():
            while True:
                key = term.inkey()
                if key.code == term.KEY_UP or key == "k":
                    selected = (selected - 1) % len(labels)
                elif key.code == term.KEY_DOWN or key == "j":
                    selected = (selected + 1) % len(labels)
                elif key.code == term.KEY_ENTER or key in ("\r", "\n"):
                    print()
                    return selected
                elif key == "q" or key.code == term.KEY_ESCAPE:
                    print()
                    return None
                else:
                    continue
                draw(first=False)
    finally:
        print(term.normal_cursor, end="", flush=True)


def _select_local_iso(iso_dir):
    if os.path.isdir(iso_dir):
        names = sorted(filter(lambda f: f.lower().endswith(".iso"), os.listdir(iso_dir)))
    else:
        names = []
    if len(names) == 0:
        print(f"No .iso files found in {iso_dir}", file=sys.stderr)
        sys.exit(1)
    index = _tui_select("Select a local ISO file", names)
    if index is None:
        return None
    return names[index]


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    state_dir = os.getcwd()
    iso_dir = os.path.join(script_dir, "ISO")

    selection = _tui_select("Select an OS to use", [label for label, _, _, _ in CHOICES])
    if selection is None:
        print("Cancelled.")
        sys.exit(0)

    label, resolver, copr, raw = CHOICES[selection]

    url = None
    if resolver is LOCAL:
        iso_name = _select_local_iso(iso_dir)
        if iso_name is None:
            print("Cancelled.")
            sys.exit(0)
    elif resolver is None:
        prev_url = ""
        durl_path = os.path.join(state_dir, ".durl")
        if os.path.isfile(durl_path):
            with open(durl_path) as f:
                prev_url = f.read().strip()
        prompt = "Enter URL of the ISO"
        if prev_url:
            prompt += f" ({prev_url})"
        prompt += ": "
        url = input(prompt).strip() or prev_url
        if not url:
            print("No URL provided.")
            sys.exit(1)
    else:
        print(f"Finding {label} installer ISO...")
        try:
            url = resolver()
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        print(f"Found: {url}")

    if url is not None:
        iso_name = url.rstrip("/").split("/")[-1].split("?")[0]
        if ".iso" in iso_name:
            iso_name = iso_name[: iso_name.index(".iso") + 4]

        os.makedirs(iso_dir, exist_ok=True)

        iso_path = os.path.join(iso_dir, iso_name)
        if os.path.isfile(iso_path):
            print(f"ISO {iso_name} already exists")
        else:
            print(f"Downloading {iso_name}...")
            try:
                _download(url, iso_path)
            except (OSError, urllib.error.URLError) as e:
                if os.path.isfile(iso_path):
                    os.remove(iso_path)
                print(f"Download failed: {e}", file=sys.stderr)
                sys.exit(1)

        # Only remembered for the "Custom ISO download link" prompt
        with open(os.path.join(state_dir, ".durl"), "w") as f:
            f.write(url + "\n")

    with open(os.path.join(state_dir, ".diso"), "w") as f:
        f.write(iso_name + "\n")
    with open(os.path.join(state_dir, ".use_copr"), "w") as f:
        f.write("1\n" if copr else "")
    with open(os.path.join(state_dir, ".raw_iso"), "w") as f:
        f.write("1\n" if raw else "")

    print(f"ISO ready: ISO/{iso_name}")


if __name__ == "__main__":
    main()
