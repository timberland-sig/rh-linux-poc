# The Red Hat NVMe/TCP Boot POC

This repository contains packages, scripts and instructions to assit in the set up and deployment of a QEMU based NVMe/TCP boot POC. The prerequisites for this POC include:

1. An X86_64 based hardware platform with 32GB of memory, 12 (VT-x) cores, at least 20GB of spare storage space.
2. A hardwired ethernet connection with access to a DHCP server and the public network.
3. A recent version of **Fedora 44** installed on your host - this will be your hypervisor.
4. A user account with with [sudo](https://developers.redhat.com/blog/2018/08/15/how-to-enable-sudo-on-rhel#:~:text=DR%3A%20Basic%20sudo-,TL%3BDR%3A%20Basic%20sudo,out%20and%20back%20in%20again) access so you can administer the hypervisor.
5. (optional) A user account with [git](https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup) configured so you can modify code.
6. (optional) A valid github login with an [ssh key](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account) configured
7. (optional) A valid [copr](https://docs.pagure.org/copr.copr/user_documentation.html#quick-start) account. This requires a [FAS](https://accounts.fedoraproject.org/) account.

This POC was developed on a [ThinkPad T Series
Laptop](https://www.lenovo.com/us/en/c/laptops/thinkpad/thinkpadt) using a
modified version of **Fedora 44** with an [upstream QEMU
library](https://www.qemu.org/download/) installed. It's
best to use a current version of Fedora for a hypervisor, if possible.

*NOTE: The scripts used in this repository are all designed to be run from
a user account with sudo root access. It is not advised to run these scripts on
a production machine unless you know what you are doing. Some scripts will
modify the configuration of your host computer with sudo access by: installing
packages, creating networks, mounting and unmounting file systems and modifying
some configuration settings in `/etc` and `/usr/libexec`.*

# Quick Start with the prebuilt environment:

1. **Install prerequisites**
  ```
  sudo dnf install -y git unzip make
  ```

2. **Clone the repository:**
  ```
  git clone https://github.com/timberland-sig/rh-linux-poc.git
  cd ./rh-linux-poc
  ```

3. **If this is your first time downloading this repository, you can simply run:**
  ```
  make quickstart
  ```

It will essentially run the following commands to download and install the *prebuilt* Timberland SIG NVMe/TCP Boot test environment:

```
make user       # this will install essential packages - only has to be ran once
make virt       # this will install QEMU (only on Fedora) - only has to be ran once
make edk2_zip   # this will download and install the Timberland-sig artifacts - only has to be ran once
make net        # this will modify your hypervisor network - run this only once
```

After running the install, you can optionally use:
```
./setup.sh test   # this will automatically set up both VMs (target-vm and host-vm)
                  # ↳ starts target-vm with VNC on :0 and host-vm setup with VNC on :1
                  # ↳ useful for quick testing and automated setups
```

Run `make help` to see all available top-level targets.

In case of problems consult the [Set up your Hypervisor](#set-up-your-hypervisor) section below.
The next step is to go to [Setup your Virtual Machines](#setup-your-virtual-machines) and install the `host-vm`.

# How it works:

We create two Virtual Machines connected with two virtual networks.  The first
is a NVMe/TCP soft target (`target-vm`), the second is a NVMe/TCP host
(`host-vm`).  On the `host-vm` we will execute the UEFI firmware with QEMU. The
firmware will connect to the nvme1n1 device on the remote `target-vm` with NVMe/TCP,
load the kernel, take over the boot process by using the information provided by the UEFI
firmware via the NBFT table.

```
                                         host-gw
           host-vm               -----------------------             target-vm
     ----------------------      |      hypervisor     |      -------------------------
     |     QEMU+UEFI      |      |                     |      |         QEMU          |
     |                 enp0s4 <--|--- br0 WAN (dhcp) --|--> enp0s4                    |
     |      nvme0n1       |      |                     |      |        nvme0n1        |
     |      EFIDISK       |      |                     |      |    target-vm rootfs   |
     |                    |      |                     |      |                       |
     |  NVMe/TCP host     |      |                     |      |     NVMe/TCP target   |
     |        |        enp0s5 <--|   br1 LAN (static)  |--> enp0s5        |           |
     |        |           |      |                     |      |           |           |
     |     nvme1n1     enp0s6 <--|   br2 LAN (static)  |--> enp0s6     nvme1n1        |
     |     rootfs         |      |                     |      |     host-vm rootfs    |
     |                    |      |                     |      |                       |
     ----------------------      |                     |      -------------------------
                                 -----------------------
```

Router Config

```
                                       router
           host-vm               ----------------------             target-vm
     ----------------------      |        QEMU        |      -------------------------
     |     QEMU+UEFI      |      |                    |      |         QEMU          |
     |      nvme0n1       |      |       router       |      |        nvme0n1        |
     |                    |      |     dhcp server    |      |                       |
     |    NVMe/TCP host   |      |                    |      |     NVMe/TCP target   |
     |                    |      |      enp0s5        |      |                       |
     |         (dhcp)  enp0s5 <--|--  br1 (static)  --|--> enp0s5 (dhcp)             |
     |                    |      |                    |      |                       |
     |                    |      |      enp0s6        |      |                       |
     |         (dhcp)  enp0s6 <--|--  br2 (static)  --|--> enp0s6 (dhcp)             |
     |                    |      |                    |      |                       |
     |                    |      |      enp0s4        |      |                       |
     |                 enp0s4 <--|-- br0 WAN (dhcp) --|--> enp0s4                    |
     ----------------------      |                    |      -------------------------
                                 ----|-----|-----|----
                                     |     |     |
                                 ----|-----|-----|----
                                 |  br0   br1   br2    |
                                 |                     |
                                 |      hypervisor     |
                                 |                     |
                                 -----------------------

```
When connecting to a physical storage array:

```
                                             host-gw
           host-vm               ---------------------------------
     ----------------------      |         hypervisor            |
     |     QEMU+UEFI      |      |                        br0    |
     |                 enp0s4 <--|------- WAN (dhcp) ------+     |
     |      nvme0n1       |      |                         |     |
     |      EFIDISK       |      |                         |     |
     |                    |      |                         |     |
     |  NVMe/TCP host     |      |        br1              |     |
     |        |        enp0s5 <--|-- LAN --+               |     |
     |        |           |      |         |       br2     |     |
     |     nvme1n1     enp0s6 <--|-- LAN -----------+      |     |
     |     rootfs         |      |         |        |      |     |
     |                    |      |         |        |      |     |
     ----------------------      ---------eth0-----eth1---eno*----
                                           |        |      |
                                           |        |      |
                                          \|/      \|/    \|/
                                           |        |      |
                                   ---------------------------------
                                   |        Storage Array          |
                                   |                               |
                                   |         NVMe/TCP target       |
                                   |          port0   port1        |
                                   |            |       |          |
                                   |             nvme1n1           |
                                   |         host-vm rootfs        |
                                   |                               |
                                   ---------------------------------
```
# Directories and files

Directories and files are explained here:

| Directory | File  | Description |
| :-----   | :----  | :----      |
| `nvme_rpm` |  -  | Contains the git submodule for https://github.com/timberland-sig/nvme-cli. The rpm is generated using this source code with the `nvme-cli.spec` file located in this directory. The code used to generate the rpm can be developed and changed by working in the provided *nvme_rpm/nvme-cli* git repository.  Normal git workflows apply. |
| nvme_rpm | nvme-cli.spec | A modified version of the Fedora nvme-cli.spec file from: https://src.fedoraproject.org/rpms/nvme-cli/blob/rawhide/f/nvme-cli.spec. This spec file has been modified to work with the timberland-sig nvme-cli source code in this submodule.
| `dracut_rpm` | - | Contains the git submodule for https://github.com/timberland-sig/dracut-ng. The rpm is generated using this source code with the `dracut.spec` file located in this directory. The code used to generate the rpm can be developed and changed by working in the provided *dracut_rpm/dracut* git repository.  Normal git workflows apply. |
| `dracut_rpm` | dracut.spec | A modified version of the Fedora dracut.spec file from:  https://src.fedoraproject.org/rpms/dracut/blob/rawhide/f/dracut.spec. This spec file has been modified to work with the timberland-sig dracut source code in this submodule. |
|  - | `.env.example` | Template listing all configurable variables with their defaults. Copy to `.env` to get started — see [Customizing Configuration](#customizing-configuration). |
|  - | `.env` | **User-created** (gitignored). Persistent overrides for variables defined in `defaults.sh`. Sourced automatically before defaults are applied, so values set here take precedence. |
|  - | `defaults.sh` | Contains global variables which control the test bed configuration. If you need to change something, look here first. Variables can be overridden by placing them in the `.env` file or by setting them as environment variables before sourcing this file. |
|  - | `rmp_lib.sh` | Contains global functions used by the scripts in the `nvme_rpm` and `dracut_rpm`  subdirectories. |
| `vm-lib` | - | Contains shared scripts and functions used by both *target-vm* and *host-vm* subdirectories. Includes common network setup scripts and Makefile targets. |
| `vm-lib` | `common.sh` | Contains global functions used by the scripts in the `target-vm` and `host-vm` subdirectories. |
| `vm-lib` | `netsetup.sh` | Unified network setup launcher script used by both VMs. |
| `vm-lib` | `remote-netsetup.sh.in` | Template of the script that runs on the VMs to configure their network interfaces and, in `static` router mode, the default gateway, static routes, DNS servers, and hostname. Rendered by `build-remote-netsetup.sh`. |
| `vm-lib` | `build-remote-netsetup.sh` | Renders `remote-netsetup.sh.in` with per-VM MAC/IP/gateway/route/DNS parameters baked in via `envsubst`. Invoked by `vm-lib/netsetup.sh` via the `vm-lib/Makefile` `.build/remote-netsetup.sh` target. |
| `host-vm` | - |Contains the scripts and files needed to create and run your QEMU host virtual machine. |
| `target-vm` | - | Contains the scripts and files needed to create and run your QEMU target virtual machine. |
| `router` | - | Contains the scripts and configuration files needed to provision and manage the router VM (an Incus system container). Provides firewall, DHCP, and routing services between the `target-vm` and `host-vm`. |
| `router` | `addresses.sh` | Defines IP addresses, subnets, and interface names for all router-side networks. Sourced by `router/netsetup.sh`, `target-vm/netsetup.sh`, and `host-vm/netsetup.sh`. Also writes computed `TARGET_V4_CIDR*` / `HOST_V4_CIDR*` values back to the root `.env` file. |
| `router` | `netsetup.sh` | Configures the router VM's network interfaces via NetworkManager, loads the nftables firewall ruleset, and deploys the Kea DHCPv4 server configuration inside the Incus container. |
| `router` | `Makefile` | Build targets for managing the router Incus container. |
| `router` | `.env.example` | Template listing all configurable router variables (interface names, IPs, subnets) with their defaults. Copy to `.env` to override. |
|`edk2`    | Contains the timberland-sig edk2 repository. The built artifacts are contained in: *edk2/edk2/Build/OvmfX64/DEBUG_GCC5/X64*.  The spefic artifacts needed to boot with nvme/tcp are moved to: *host-vm/eficonfig/NvmeOfCli.efi*, *host-vm/OVMF_CODE.fd* and *host-vm/vm_vars.fd*. |

Proposed changes and patches should be sent to the repsective repositories at:
https://github.com/timberland-sig

## Customizing Configuration

All testbed variables (MAC addresses, IP addresses, UUIDs, NQNs, bridge names,
port numbers, mirror URLs, etc.) have sensible defaults in `defaults.sh`. To
override any of them **persistently** without editing tracked files, use a `.env`
file:

1. Copy the template:
   ```
   cp .env.example .env
   ```
2. Edit `.env` and change only the variables you need. The file is sourced by
   `defaults.sh` before its own assignments, so any variable set in `.env` takes
   precedence.
3. `.env` is listed in `.gitignore`, so your local changes will never be
   committed or conflict with upstream updates.

Some scripts also write back to `.env` to keep computed state persistent across
terminal sessions. For example, the router's address configuration
(`router/addresses.sh`) stores the resolved `TARGET_V4_CIDR*` and `HOST_V4_CIDR*`
values in `.env` so they survive across separate shell sessions.

### `WORKAROUND_NBFT_STATIC_ROUTING_BUG`

In `static` router mode, NBFT connections generated from the firmware table
carry a default gateway (192.168.31.1/192.168.32.1 on the host-vm). Multiple
competing default routes break internet connectivity in the VM.
`WORKAROUND_NBFT_STATIC_ROUTING_BUG` (default `1`, defined in `defaults.sh`)
gates a workaround in `apply_nbft_workaround()` in `vm-lib/remote-netsetup.sh.in`
that replaces each NBFT default gateway with a static route to the NVMe/TCP
target subnet behind that gateway. Set it to `0` to disable the workaround,
e.g. when verifying a fix for the underlying OS bug.

# Getting Started

Step by step instructions for creating your QEMU Virtual Machines.

## Set up your Hypervisor

Run `make user` - This will install some prerequisite rpms and
validate that your user account is correctly configured.  If this script shows
an error, correct the problem and run it again.

Run `make net` - This will modify your hypervisor network configuration and
create three bridged networks. Run this with caution because it will
change your network config. Running this from a remote shell may
disconnect your session. When in doubt, configure the bridged networks yourself, manually.

During setup, you will be prompted to configure IP addresses for each bridge. You can:
- enter an IP address in CIDR notation (e.g., `192.168.101.1/24`) for static addressing,
- enter `dhcp` to use dynamic addressing,
- press `Enter` to accept the default value.

This enables connecting virtual bridges to physical network interfaces, allowing the `host-vm` to access external NVMe targets on the network. For example, if you have an NVMe storage array reachable via one the network interfaces, you may choose
to bridge `br1` or `br2` with that interface and thus obtain the ability to test NVMe/TCP boot from that storage array.

**CAUTION:** Mistyping the IP addresses is the most common configuration mistake we encounter.
If you find NVMe/TCP boot not working later, please double-check all IP address configurations.

| Network  | Decription |
| :-----   | :----      |
| `br0`    | A bridged public gateway network that requires DHCP  |
| `br1`    | a virtual bridged network (default: static address `192.168.101.1/24`) |
| `br2`     | a virtual bridged network (default: static address `192.168.110.1/24`) |

Run `make virt` - This will install the needed qemu-kvm packages
and change the permissions of `/etc/qemu/bridge.conf` and
`/usr/libexec/qemu-bridge-helper`. This will allow qemu to run from your user
account.

*Note: this only works with Fedora and should be run with caution. When in
doubt, install and setup qemu yourself, manually.*

Run `make edk2_zip` - This will download the latest Timberland-SIG release of the EDK2 firmware
and prepare it for use by the `host-vm`. Use `make edk2` to build from source instead.

# Setup your Virtual Machines

If your hypervisor is on a remote system, you can use `make <target>`
argment and connect to the VM console with `vncviewer` on your local machine.

*Note that changing the specific configuration — in terms of IP and MAC
addresses, HOSTNQNs, etc. — can be done by creating a `.env` file
(see [Customizing Configuration](#customizing-configuration)) or by
modifying `defaults.sh` directly.*

Also note that the scripts and `Makefile`s in the `host-vm` and `target-vm` directories are
context sensitive. You can only run these scripts as: `./vm.sh` or
`make <target>` in the directory where they exist.

## Installing Fedora

Each QEMU VM (`host-vm` and `target-vm`) will need to be installed as a part of
the test bed setup.  During the installation process you can use all of the
defaults for installation.  The only change in defaults needs be: *be sure to
create a root account with ssh access*.

| Fedora Install Step  | Action |
| :-----               | :----      |
| **Select Language**  | Click `Continue` |
| **This is unstable, pre-release software**  |  Click `I want to procced` |
| **Installation Destination** | The disk is pre-selected.  Simply Click `Done` |
| **Root Account** | Click `Enable root account` |
| enter Root Password | - [x] Allow root SSH login with password |
| **User Creation** | *Optional: Create a user account if wanted. All POC configuration will use the root account.* |
| final step | Click `Begin installation` |
| **INSTALLATION PROGRESS** | Click `Reboot System` when done|
| Complete the installation | It is important to wait for the VM to cleanly reboot in order to complete the installation. |

After the VM reboots login to the *root* account to be sure everything is
working. The VM should now be reachable through `enp0s4` which is the DHCP
controlled management network on the hypervisor's `br0` bridged network;
`enp0s5` and `enp0s6` are statically configured and unconnected. Use the `ip
-br addr show` and `nmcli dev status` commands to see if the networks are there
and correctly working.

### Non Red Hat distributions

Using installation ISOs of other Linux distributions than Red Hat is possible
and supported with this testbed as well. A few notes:
- **For Debian**: At the time of writing, `nvmetcli` is only shipped with Debian Sid.
  Therefore, only Debian Sid can be used for the `target-vm` if the automation is to work
  correctly.

## The ./netsetup.sh script

During the installation of both VMs the `./netsetup.sh` script will be
run. This script will create a VM specific network configuration for that VM.
It is important to specify the IP address parameter correctly.

**Make sure you run it from the correct working directory** (`target-vm/` or `host-vm/`)

```
 Usage: netsetup.sh [--gen-nqn] [IP_ADDRESS]

 Configures the network of rh-linux-poc

  IP_ADDRESS   - Host interface IP address (default: localhost)
  --gen-nqn    - Generate a fresh random NQN

   E.g.:
          ./netsetup.sh 192.168.0.63
          ./netsetup.sh --gen-nqn
```

## Create the `target-vm`

You must `cd ./target-vm` to run the scripts needed to start the `target-vm`.

### Step 1 Install the `target-vm`

#### Method 1 Automated installation (Red Hat family distributions)

If the OS on your downloaded ISO belongs to the Red Hat family, you can install the target VM automatically.
Run `make help` to see all available options, then run:

```
make auto-start
```
to start the VM with the pre-installed disk.

**Note**: The automated installation uses the Anaconda kickstart configuration produced from in `anaconda-ks.cfg.template`.
You will be asked to provide a `root` password for the `target-vm` at the beginning of the setup.
If you are not running this as root, you will also be asked for **your** `sudo` password afterwards. Do not confuse these!

If you are running this on a remote machine, the QEMU console window will not appear while the `target-vm` is auto-installing.
The terminal will be blocked as if it was hanging, but **it is not**. The OS is being installed in the background.
Both a success and a failure will terminate the command, so **DO NOT TERMINATE** it yourself nor interrupt it (with `Ctrl+C` for example)!!!
You may, however, observe the installation over VNC with `vncviewer <hostname>:0`.

#### Method 2 Manual installation

For any other distribution or if you prefer manual installation:

- Run `make start` to start a manual installation from an ISO
- Connect to the VM console and complete the OS installation
- **Important**: Create a root account with SSH access during installation
- After installation, **reboot**, login as the `root` user and **shutdown** the `target-vm`.
- Run `make start` again to continue the setup.

Run `make help` to see all available targets and configuration options.

### Step 2 Login to the `target-vm`

Login to the root account on the `target-vm` and display the network configuration.

For example:

```
[root@fedora ~]# ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s4           UP             192.168.0.63/24 2601:195:4000:62f:f67c:bf12:3bd0:f4bb/64 fe80::e1e:bd3c:3c79:cfbe/64
enp0s5           UP             fe80::6944:6969:83d:aef1/64
enp0s6           UP             fe80::6e22:d7dd:43f0:5e21/64
```

### Step 3 Run `./netsetup.sh` on the hypervisor

The `./netsetup.sh` utility is ran on the hypervisor in the `target-vm` directory. If you chose a slave physical interface,
for `br0`, you **must** pass the IP address of the `target-vm` on `enp0s4` (the default network management interface may have
a different name) as a parameter. You obtained that in the previous step from the `ip -br addr show`
command on the `target-vm`. If omitted, it defaults to `localhost`. The parameter **must** be omitted if the `br0` is not linked
to a physical interface. The script leverages password-less login using SSH keys.
You will only be prompted for the `root` password once.

The soft target IP addresses are be configured via environment variables `TARGET_V4_CIDR2` and `TARGET_V4_CIDR3`
(defaults: `192.168.101.20/24` and `192.168.110.20/24`).

Example:

```
./netsetup.sh 192.168.0.63
./netsetup.sh              # defaults to localhost
```

The `target-vm` should now be ready to serve the NVMe soft target. If you reboot the machine, a systemd service
is going to make sure the NVMe soft target is brought up again correctly.

### Using the `target-vm`

No additional work should be required on the `target-vm` after this point.
The user may choose to modify its configuration though. The `make enter`
command can be used for opening a password-less SSH connection to the `target-vm`.

## Create the `host-vm`

You need to `cd` to the `host-vm` directory to create your host virtual machine.

### Step 0 Set up NBFT variables

This step only has to be done
1. if you have freshly cloned this repository (a fresh setup),
2. if the `vm_vars.fd` gets deleted, or
3. after running `make clean-config` or `make reconfig` since you may have changed the attempt configuration.

You need to program the NBFT which is programmed by boot variables held in the `vm_vars.fd` file.
This file is initialized by using the *attempt* arguments.

First run:
```
make setup
```
The setup allows configuring up to 4 boot attempts. The first two can be easily configured using defaults.
For each boot attempt, you will be prompted with:
```
MAC address (default: ...):
```
Press `Enter` to use the default or enter a custom MAC address.
```
Host IP address (default: ...):
```
Press `Enter` to use the default or enter a custom IP address. This allows for example connecting to physical storage arrays instead of the virtual target-vm.
```
Subnet mask (CIDR bits 1-31 or dotted decimal, default: 24):
```
Press `Enter` for default `24` or enter another number (e.g., `16`) or dotted decimal (e.g., `255.255.0.0`).
```
Target IP address (default: ...):
```
Press `Enter` to use the default target-vm address or enter the IP of another NVMe target.
```
Port number (default: 4420):
```
Press `Enter` to use the default NVMe/TCP port or enter a custom port.
```
Use discovery NQN? (y/n):
```
Respond `y` to use the discovery NQN.
If you respond `n`, you may enter the NQN of the subsystem you wish to target or use the default.
```
Connection timeout (default: 3000):
```
Hit `Enter` to keep the default value of `3000` or enter a custom value.

The configuration shall then be written into `vm_vars.fd` using the `host-vm/nvmeof-utils/ovmf_vars_set` command line tool.

### Step 1 Install an OS for the `host-vm`

To install the OS on the remote drive, run:
```
make install-remote
```

A menu with operating system choices shall appear. You may choose between CentOS Stream 10, Fedora 43, Fedora 44,
the latest available Fedora version, openSUSE Leap 16.1, Ubuntu 26.10, an ISO already downloaded into `ISO/`,
or provide an HTTP(S) link to an ISO file of a distribution of your choice.

The Kickstart file is only injected into the Red Hat family images. openSUSE, Ubuntu and ISOs of your own boot
unmodified, so their installation has to be stepped through by hand. The download locations come from the
`MIRROR_*` variables in `defaults.sh`, which you may override in `.env`.

There are also `+ Copr` options. These options override the `nvme-cli` package in the resulting OS installation.
Instead of the official RPM, a custom RPM built by us is used. Use this to test with `nvme-cli-3.0`
(at the time of writing this is the fresh upstream unpackaged version). This RPM also carries the
`nvme-discoverd` subpackage - a system daemon that replaces the udev autoconnect rules from nvme-cli 2.x.

You may also use your own Copr repository by setting the `COPR_PROJECT` and `COPR_USER` variables in `.env`.

![alt uefi reset](images/uefi_iso_install.png)

Hit `Enter`.

#### Method 1 - Automatic installation (Red Hat family distributions)

By default, a similar Anaconda kickstart file is used, as was used for installing the `target-vm`.
Observe the installation process - it may fail to install to the NVMe/TCP drive.
A QEMU window will open for graphical sessions, use VNC if running the POC on a headless machine.

The installer may get stuck at the storage configuration due to the remote NVMe subsystem not being detected.
The disk may be hidden in the `Add disk` submenu. If it is not, the NVMe/TCP connection did not succeed. Check your configuration.

#### Method 2 - Manual installation

Follow the instructions on the screen and install your OS (not necessarily Fedora) on your `host-vm`.

If everything worked correctly, you should see the remote NVMe drive in
the drive selection menu of the installer.
Example from the installation of Fedora:

![alt Anaconda NBFT drive](images/anaconda_nbft_drive.png)

If you do not see it, it may be hidden in the `Add disk` submenu.

After the installation reboot, login to the root account on the `host-vm` and
display the network configuration. For example:

```
[root@fedora ~]# ip -br addr show
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s4           UP             192.168.0.216/24 2601:195:4000:62f:c84b:d6ff:fe8e:9401/64 fe80::c84b:d6ff:fe8e:9401/64
enp0s5           UP
enp0s6           UP
```

### Step 2 Run `./netsetup.sh` on the hypervisor

The `./netsetup.sh` utility is ran on the hypervisor in the `host-vm` directory. If you chose a slave physical interface,
for `br0`, you **must** pass the IP address of the `host-vm` on `enp0s4` (the default network management interface may have
a different name) as a parameter. You obtained that in the previous step from the `ip -br addr show`
command on the `host-vm`. If omitted, it defaults to `localhost`. The parameter **must** be omitted if the `br0` is not linked
to a physical interface. The script leverages password-less login using SSH keys.
You will only be prompted for the `root` password once.

The soft target IP addresses can be configured via environment variables `HOST_V4_CIDR2` and `HOST_V4_CIDR3`
(defaults: `192.168.101.20/24` and `192.168.110.20/24`).

```
...
Connection 'enp0s5' (57afa4d4-be6e-3731-a793-b257afc325cb) successfully deleted.
Connection 'enp0s5' (dfcb0891-1d25-429c-9fc8-7dd3973abc36) successfully added.
Connection successfully activated (D-Bus active path: /org/freedesktop/NetworkManager/ActiveConnection/6)
Connection 'enp0s6' (7a476fc8-8f8b-3d1f-88c6-d78d2226581e) successfully deleted.
Connection 'enp0s6' (1e546b1b-5ae2-49fa-9f87-00376e6411ce) successfully added.
Connection successfully activated (D-Bus active path: /org/freedesktop/NetworkManager/ActiveConnection/8)
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s5           UP             192.168.101.30/24 fe80::8452:4c1b:af10:f7cc/64
enp0s6           UP             192.168.110.30/24 fe80::7bb9:d0f1:daf1:d4a7/64
enp0s4           UP             10.0.2.15/24 fec0::5054:ff:fe12:3456/64 fe80::5054:ff:fe12:3456/64

enter user account name [none] :
Updating and loading repositories:
Repositories loaded.
Package "nvme-cli-2.12-1.fc42.x86_64" is already installed.
Package "libnvme-1.12-1.fc42.x86_64" is already installed.

Nothing to do.

 The setup is finished now. Enjoy using your test environment!
```

To shut the VM down from the hypervisor's terminal, run:
```
make kill
```

## Using the `host-vm`

### Connecting to the `host-vm`

The user may choose to do some experimentation or development work on the `host-vm`.
The `make enter` command can be used for opening a password-less SSH connection to the VM.

### Modifying boot attempts

To modify the NBFT attempt configuration simply edit the `host-vm/eficonfig/config` config file **or** run
```
make reconfig
```
to recreate the configuration *anew* interractively.

### Start the `host-vm` without NVMe/TCP

Simply run `make start-local` to boot from a local boot drive (that has to be manually installed with `make install-local`). For the installation simply
follow the on-screen instructions.

### To restart the `host-vm` after `shutdown -h`

For subsequent booting of the `host-vm` the NBFT/ACPI table
should not need to be programmed by running `make setup` again. To boot the
`host-vm` after shutdown run `make start-remote`. Connect to the
`host-vm` console and immediately press the ESC button to stop the countdown.
In case of boot issues (e.g. the remote drive not showing in the Boot manager),
type `reset -w` in the `Shell>` prompt to
do a warm restart. The firmware variables will be reloaded and the `host-vm` should immediately find the remote disk and boot with NVMe/TCP.

**Note:** The QEMU launch command is saved to `.build/start-vm.sh` for both VMs, useful for debugging or manual execution.

## Resetting the POC configuration

To tear down the router and reset the network configuration, run:
```
make clean
```

This will tear down the router environment and remove all bridge interfaces, restoring the original network configuration. The SSH key created during setup is preserved and must be removed manually if needed.

To reset only the network configuration without touching the router, run:
```
./teardown.sh net
```

# Automated Test Runner

The `run_tests.py` script automates NVMe/TCP boot testing by reading test configurations from JSON test specification files,
setting up network environments, generating EFI boot configurations, and executing boot tests with `pytest`.
The script first looks for the `tests/` directory. All the environments in all of these files are read and tested.
This directory is not included in this repository, but it is the
place where the user is advised to store their custom test configurations (specific to their lab/data center
setup). The user is also advised to set up a private git repository for these custom test configurations
and clone it into the `tests/` directory. Since the directory is in `.gitignore`, it is safe to do so.

If this directory does not exist, the `tests.json` file is used as a fallback.

## Requirements

- Python 3.6+
- `jsonschema` module (optional, for validation)
- `pytest` module (required for test execution)

## Quick Start

```bash
# Validate test configuration
./run_tests.py --dry-run

# Run all configured tests with pytest
./run_tests.py

# Run with verbose pytest output
./run_tests.py -v -s

# Use custom test file
./run_tests.py -t my-tests.json
```

## What It Does

1. **Validates** test configuration against `schemata/tests.json`
2. **Sets up networks** by calling `./setup.sh net` with appropriate arguments
3. **Generates** `host-vm/eficonfig/config` for each test with boot attempt parameters
4. **Executes tests** by running `make setup` and `make start-remote` in host-vm directory
5. **Verifies boot** by checking if the VM becomes responsive (SSH/ping) within timeout
6. **Reports results** using pytest's familiar test output format

## Test Configuration Structure

The `tests.json` file defines test environments and boot configurations:

```json
{
  "environments": [
    {
      "name": "Environment Name",
      "network": {
        "br0":    { "slave": "none", "hypervisorIp4": "dhcp", "targetVmIp4": "dhcp" },
        "br1": { "slave": "none", "hypervisorIp4": "192.168.101.1/24", "targetVmIp4": "192.168.101.20", "subnetMask": 24 },
        "br2": { "slave": "none", "hypervisorIp4": "192.168.110.1/24", "targetVmIp4": "192.168.110.20", "subnetMask": 24 }
      },
      "tests": [
        {
          "name": "Test Name",
          "host-uuid": "optional-uuid",
          "timeout": 120,
          "bootAttempts": [
            {
              "macAddress": "AA:BB:CC:DD:EE:FF",
              "hostIp4": "192.168.101.30",
              "targetIp4": "192.168.101.20",
              "subsystemNQN": "nqn.2014-08.org.nvmexpress.discovery",
              "port": 4420,
              "timeout": 3000,
              "subnetMask": 24
            }
          ]
        }
      ]
    }
  ]
}
```

### Test Fields

- **name**: Test description
- **timeout**: Boot timeout in seconds (10-3600, default: 120) - how long to wait for VM to become responsive
- **host-uuid**: Optional host UUID override
- **bootAttempts**: Array of NVMe/TCP boot attempt configurations

## Using Default Values

Specify `"default"` for any boot attempt field to use values from `defaults.sh`:

```json
{
  "macAddress": "default",    // Uses HOST_MAC2 for attempt 1, HOST_MAC3 for attempt 2
  "hostIp4": "default",        // Uses br1.hostVmIp4 for attempt 1, br2.hostVmIp4 for attempt 2
  "targetIp4": "default",      // Uses br1.targetVmIp4 for attempt 1, br2.targetVmIp4 for attempt 2
  "subsystemNQN": "default",  // Uses SUBNQN from defaults.sh
  "port": "default",          // Uses 4420
  "timeout": "default"        // Uses 3000
}
```

## Network Configuration

Each bridge interface configuration:

- **slave**: Network interface to bridge (e.g., `"ens1f0np0"`) or `"none"` to skip bridging
- **hypervisorIp4**: IP for hypervisor (CIDR optional, e.g., `"192.168.101.1/24"` or `"dhcp"`)
- **targetVmIp4**: IP for target VM (CIDR optional)
- **hostVmIp4**: IP for host VM (optional, CIDR optional)
- **subnetMask**: Integer (1-31), dotted decimal, or `"default"`

## Debugging boot attempts

The `host-vm/gen_discovery_conf.py` script can be used to generate a
`discovery.conf` file for the `host-vm` from the test configuration files.

```
$ ./host-vm/gen_discovery_conf.py -h
usage: gen_discovery_conf.py [-h] [-t TEST_FILE] [-o OUTPUT]

Generate discovery.conf from test configuration

options:
  -h, --help            show this help message and exit
  -t, --test-file TEST_FILE
                        Path to a specific test configuration file
  -o, --output OUTPUT   Output path (default: host-vm/.build/discovery.conf)
```

The `host-vm/netsetup.sh` script automatically builds the `.build/discovery.conf`
file from the `tests/` directory contents (if they exist) or from `tests.json`.
It then and copies it to the `host-vm`.

To test if `nvme-cli` detects your namespaces as intended, follow these steps:

- `cd host-vm`
- run `make kill` to kill a running `host-vm` instance (it is is there)
- `make install-local` and follow the OS installation instructions
- (optional) set `HOST_V4_CIDR2` and `HOST_V4_CIDR3` environment variables to IPv4
  addresses of `host-vm` network interfaces
- `./netsetup.sh [ARGS]` (use appropriate arguments for your setup)
- SSH into the VM
- run `nvme discover` and examine the discovry log page

# Virtual router

As can be seen at the beginning of this document, this POC also supports
a setup with a **router VM** placed between the `target-vm` and `host-vm`.
This `router-vm` is provisioned as an Incus system container running Fedora Linux.

The services that it provides out of the box are:
- firewall (`nftables`)
- DHCP server (`kea`, in `dynamic` mode only)
- static routing tables
- passwordless root SSH access to the `target-vm` and `host-vm`

The SSH access is set up during router provisioning: an ECDSA key pair is generated
inside the router container and the public key (also stored in `.ssh/router/id_ecdsa.pub`
on the hypervisor) is installed into the VMs' `authorized_keys` by their
`netsetup.sh` scripts. This mirrors real setups where the network administrator has
root access to the nodes they manage.

To activate the router, you first need to tear down the currently provisioned
virtual machines using:

```
make -C target-vm kill
make -C host-vm   kill
```

Alternatively, the `teardown.sh` script may be used. However, **BEWARE** that
this will **wipe the virtual drives** as well (along with the OS):
```
./teardown.sh vm
```

## Provisioning the `router-vm`

Once the setup has been cleaned up, run:
```
make router
```

The `static` mode is the default. It uses a bash script instead of a DHCP server to
configure the networks on the VMs. The script does not need to be executed by the
user - the `netsetup.sh` scripts take care of this.

The `dynamic` mode provisions a DHCP server that takes care of configuring the host
and the target automatically. It can be selected with:
```
make router-dynamic
```

Both modes are also available through `./setup.sh router [dynamic|static]` (or the
`make router-static` alias). Switching between modes reconfigures the router: if a
router was set up in the `dynamic` mode and then subsequently `./setup.sh router static`
is invoked again, the DHCP server is removed. The inverse applies too - if the DHCP is
missing in `dynamic` mode, it is (re)installed.

_Note that the script shall install the `incus` container engine, which requires the provision
of SubUIDs and SubGIDs. The user is expected to resolve any errors that occur manually._

**WARNING:** Beware that when using `static` mode with `br0` provisioned, the VMs will have **absolutely no
network configuration** out of the box! Moreover, if you change the DHCP setup to a static setup
without re-installing the OS in between, there will likely be leftover configuration that will need to be updated.
That **does not** mean that the configuration is necesarily bad and that an OS reinstall is necessary - sometimes
this may mean less manual work, sometimes more, depending on how exactly does the existing configuration clash
with the intended one.

## Provisioning the VMs

Once the `router-vm` is running, the `target-vm` and `host-vm` may be started too.
Their startup sctipts will automatically detect that the router is running
and hook up to the proper virtual bridges. Their `netsetup.sh` scripts must be run again:

```
./netsetup.sh <IP_ADDR>
```

The IP addresses of the VMs on their management interface can be set
in the `router-vm/.env` file. This file does not exist by default, but can be created
by copying the `router-vm/.env.example` file into `router-vm/.env`.

```shell
# Router VM network configuration
# Copy to .env and modify as needed.

# Target-side subnets (192.168.2x)

# This is the name of the interface as it shows inside the container.
# Usualy, this does not need to be changed.
TARGET1_IFACE=eth3

# This is the subnet that machines reachable over the said interface will belong into.
TARGET1_V4_CIDR=192.168.20.0/24

# This IP address is what the router-vm gets on the said interface.
TARGET1_V4_IP=192.168.20.1

TARGET2_IFACE=eth4
TARGET2_V4_IP=192.168.21.1
TARGET2_V4_CIDR=192.168.21.0/24
```

The `router-vm/.env.example` file contains the default values for the IP addresses.
The QEMU VMs always recieve an IPv4 address with the last of the 4 bytes set to `2`.
For example, the `target-vm` shall have the the address `192.168.20.2` on its
management interface.

The root `.env.example` file also contains the `DNS_SERVERS` variable.
It is a comma-separated list of IPv4 addresses of DNS servers the VMs are
going to use. You may need to override this if your network administrator
blocks access to public DNS servers (this is the case in some corporate settings).

The VMs _are_ reachable via these addresses from the hypervisor directly,
because the hyervisor machine recieves IPv4 addresses from the DHCP server
on these interfaces as well. This behaviour can be easily disabled in `NetworkManager`
on the hypervisor, but is useful for debugging and general setup.

In case of the `target-vm`, re-running `netsetup.sh` is crucial since the
NVMe/TCP soft target must be re-configured with new addresses.

# For developers

## Build all Timberland-sig artifacts

Run `make devel` - This clones all of the timberland-sig
repositories, builds all needed artifiacts and rpms, and installs them in your
personal copr repo. It then to creates a bootable iso image with the
[lorax](https://weldr.io/lorax/lorax.html) uility. Artifacts and rpms are
created in the follow directories:

| Directory  | Decription |
| :-----   | :----      |
| `lorax_results` | contains the bootable iso generated from the build process. This iso is created using the generated rpm from your `copr.fedorainfracloud.org` project. The specific location of the iso is: *lorax_results/images/boot.iso*`.  This is the default iso used by the *host-vm\vm.sh* and *target-vm\vm.sh* scripts.|
| `copr.fedorainfracloud.org` | Contains rpms for nvme-cli (with the `nvme-discoverd` daemon), libnvme and dracut. (e.g.: see [johnmeneghini's](https://copr.fedorainfracloud.org/coprs/johnmeneghini/timberland-sig/) copr repository. |

## Developer Build

The devel build is designed to help create custom rpms (nvme-cli and dracut) and publish them in a Copr repository. These rpms can be used to build a custom fedora boot.iso for development and testing.

1. Create your user account, enable [sudo](https://developers.redhat.com/blog/2018/08/15/how-to-enable-sudo-on-rhel#:~:text=DR%3A%20Basic%20sudo-,TL%3BDR%3A%20Basic%20sudo,out%20and%20back%20in%20again) access, and configure your github [ssh-key](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account).
2. Set up a [copr](https://docs.pagure.org/copr.copr/user_documentation.html#quick-start) user account and add [.config/copr](https://copr.fedorainfracloud.org/api/) to your user account.
3. Edit the `.env` file and set the `COPR_USER` and `COPR_PROJECT` variables (c.f. `corp-cli whoami` and `corp-cli list`) for your personal project.

Now run the following commands to develop and build your rpms. Example:

```
cd nvme_rpm
make rpm
make copr
```

This will build your nvme-cli rpm and publish it a the Copr project defined by `COPR_USER` and `COPR_PROJECT`.

Alternatively, you can use the following build all of rpms locally.

```
  ./setup_extra.sh mock fedora-44  # this will build all needed rpms and artifacts and create a fedora-37 bootable iso
```

**END**
