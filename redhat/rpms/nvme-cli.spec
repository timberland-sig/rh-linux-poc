# SPDX-License-Identifier: GPL-2.0-or-later

Name:           nvme-cli
Version:        3.3
Release:        2
Summary:        NVMe management command line interface

License:        GPL-2.0-only
URL:            https://github.com/linux-nvme/nvme-cli
Source0:        %{url}/archive/v%{version_no_tilde}/%{name}-%{version_no_tilde}.tar.gz

BuildRequires:  gcc gcc-c++
BuildRequires:  swig
BuildRequires:  python3-devel

BuildRequires:  meson >= 1.7
BuildRequires:  json-c-devel >= 0.18
BuildRequires:  openssl-devel
BuildRequires:  dbus-devel
BuildRequires:  keyutils-libs-devel
BuildRequires:  kernel-headers
BuildRequires:  kmod-devel
BuildRequires:  perl-interpreter
BuildRequires:  systemd-devel >= 253
BuildRequires:  libarchive-devel

BuildRequires:  systemd-rpm-macros

Requires:       util-linux
Recommends:     nvme-discoverd
Recommends:     kmod-libs
Recommends:     libarchive

%description
nvme-cli provides command line tools for managing NVM Express (NVMe)
devices on Linux. It supports local drives and NVMe over Fabrics
connections using TCP, RDMA, and Fibre Channel. Commands cover device
discovery, configuration, namespace management, firmware updates, and
health monitoring, with additional commands for vendor-specific features.

%package -n nvme-discoverd
Summary:        NVMe over Fabrics discovery and connection management daemon
License:        GPL-2.0-only
Requires:       %{name}%{?_isa} = %{version}-%{release}
Requires:       systemd >= 253
Requires:       systemd-udev
%{?systemd_ordering}

%description -n nvme-discoverd
nvme-discoverd discovers NVMe over Fabrics controllers and maintains their
connections. It uses firmware boot information, host configuration, and
discovery controller information, including Fibre Channel discovery.
Connection attempts run through nvme-cli in systemd services.

The daemon is an experimental replacement for the legacy udev and systemd
autoconnect mechanism. Installing this package enables nvme-discoverd.service
by default, subject to local systemd preset policy.

%package -n libnvme3
Summary:        Library for NVMe device management
License:        LGPL-2.1-or-later

%description -n libnvme3
libnvme3 provides a C API for discovering and managing NVMe devices on
Linux. It supports device topology scanning, command submission, NVMe over
Fabrics connections, the NVMe Management Interface, and self-encrypting
drive management.

This package contains the shared library and vendor connection defaults.

%package -n libnvme3-devel
Summary:        Development files for libnvme3
Requires:       libnvme3%{?_isa} = %{version}-%{release}
License:        LGPL-2.1-or-later

%description -n libnvme3-devel
This package contains the C header files, linker symlink, and pkg-config
metadata needed to build applications using libnvme3.

%package -n libnvme3-doc
Summary:        API manual pages for libnvme3
License:        LGPL-2.1-or-later
BuildArch:      noarch

%description -n libnvme3-doc
This package contains manual pages documenting the libnvme3 C API,
including its functions, data structures, and enumerations.

%package -n python3-libnvme3
Summary:        Python 3 bindings for libnvme3
License:        LGPL-2.1-or-later
Requires:       libnvme3%{?_isa} = %{version}-%{release}
%{?python_provide:%python_provide python3-libnvme3}

%description -n python3-libnvme3
This package provides Python 3 bindings for libnvme3 through the
libnvme3.nvme module. Applications can inspect the NVMe device topology,
manage controllers and namespaces, and read NVMe over Fabrics connection
configuration.

%prep
%autosetup -p1 -n %{name}-%{version_no_tilde}

%build
%meson --buildtype=release \
        -Dudevrulesdir=%{_udevrulesdir} \
        -Dsystemddir=%{_unitdir} \
        -Ddocs=man \
        -Dnvme=enabled \
        -Dlibnvme=enabled \
        -Dfabrics=enabled \
        -Dnvme-discoverd=enabled \
        -Dplugin-modules=enabled \
        -Dnvmf-autoconnect=disabled \
        -Dnvme-keysd=disabled \
        -Dkmip=disabled \
        -Dmdns=disabled \
        -Dmi=enabled \
        -Dtop=enabled \
        -Dpython=enabled \
        -Dpypi=false \
        -Djson-c=enabled \
        -Dlibkmod=enabled \
        -Dlibdbus=enabled \
        -Dopenssl=enabled \
        -Dliburing=disabled \
        -Dlibarchive=enabled \
        -Dhtmldir=%{_pkgdocdir}
%meson_build

%install
%meson_install --skip-subprojects
%{__install} -D -pm 644 README.md %{buildroot}%{_pkgdocdir}/README.md
%{__install} -D -pm 644 SECURITY.md %{buildroot}%{_pkgdocdir}/SECURITY.md
%{__install} -d -m 755 %{buildroot}%{_presetdir}
echo 'enable nvme-discoverd.service' > %{buildroot}%{_presetdir}/80-nvme-discoverd.preset
chmod 644 %{buildroot}%{_presetdir}/80-nvme-discoverd.preset

%post -n nvme-discoverd
%systemd_post nvme-discoverd.service

%preun -n nvme-discoverd
%systemd_preun nvme-discoverd.service

%postun -n nvme-discoverd
%systemd_postun_with_restart nvme-discoverd.service

%files
%license LICENSE LICENSES
%doc %{_pkgdocdir}
%{_sbindir}/nvme
%{_libdir}/nvme-cli/
%{_mandir}/man1/nvme*.gz
%{_mandir}/man5/nvme*.gz
%{_datadir}/bash-completion/completions/nvme
%{_datadir}/zsh/site-functions/_nvme

%dir %{_sysconfdir}/nvme
%config(noreplace) %{_sysconfdir}/nvme/nvme-fabrics.conf.sample
%ghost %{_sysconfdir}/nvme/config.json
%ghost %{_sysconfdir}/nvme/discovery.conf

%{_udevrulesdir}/65-persistent-net-nbft.rules
%{_udevrulesdir}/70-nvmf-keys.rules
%{_udevrulesdir}/80-nvmf-storage_arrays.rules

%files -n nvme-discoverd
%{_sbindir}/nvme-discoverd
%{_mandir}/man8/nvme-discoverd.8.gz
%{_unitdir}/nvme-discoverd.service
%{_sysconfdir}/nvme/nvme-discoverd.conf.sample
%{_presetdir}/80-nvme-discoverd.preset

%files -n libnvme3
%license libnvme/COPYING
%{_libdir}/libnvme3.so.1
%{_libdir}/libnvme3.so.1.0.0
%dir %{_prefix}/lib/nvme
%{_prefix}/lib/nvme/vendor.d

%files -n libnvme3-devel
%{_libdir}/libnvme3.so
%dir %{_includedir}/libnvme3
%{_includedir}/libnvme3/libnvme.h
%{_includedir}/libnvme3/libnvme-mi.h
%dir %{_includedir}/libnvme3/nvme
%{_includedir}/libnvme3/nvme/*.h
%dir %{_includedir}/libnvme3/nvme/generated
%{_includedir}/libnvme3/nvme/generated/*.h
%{_includedir}/libnvme3/libnvme-sed.h
%dir %{_includedir}/libnvme3/sed
%{_includedir}/libnvme3/sed/*.h
%{_libdir}/pkgconfig/libnvme3.pc

%files -n libnvme3-doc
%license libnvme/COPYING
%{_mandir}/man2/*-libnvme3.2*

%files -n python3-libnvme3
%license libnvme/COPYING
%dir %{python3_sitearch}/libnvme3
%{python3_sitearch}/libnvme3/*

%changelog
* Wed Dec 30 2026 Tomas Bzatek <tbzatek@redhat.com> - 3.3-2
- Enable libarchive
- Enable nvme-discoverd.service by default
- Enable D-Bus support for NVMe-MI endpoint discovery
- Fix runtime dependencies, daemon scriptlets and subpackage file ownership
- Correct Python bindings license
- Update package summaries and descriptions to match their contents

* Fri Dec 04 2026 Vojtech Trefny <vtrefny@redhat.com> - 3.3-1
- Update to 3.3
- Enable plugin modules, installed in %%{_libdir}/nvme-cli
- Ship libnvme vendor.d defaults in /usr/lib/nvme/vendor.d
- Update the udev rules list: drop 70-nvmf-registry and 71-nvmf-*.rules,
  add 80-nvmf-storage_arrays.rules
- Make kmod-libs a weak dependency (libkmod is loaded at runtime now)
- Fix doubled %%_sysconfdir prefix in ghost config file paths

* Tue Nov 03 2026 Michal Rábek <mrabek@redhat.com> - 3.2-1
- Update to 3.2

* Tue Oct 13 2026 Michal Rábek <mrabek@redhat.com> - 3.1-2
- Enable nvme-discoverd

* Mon Sep 21 2026 Tomas Bzatek <tbzatek@redhat.com> - 3.1-1
- Update to 3.1

* Wed Sep 09 2026 Tomas Bzatek <tbzatek@redhat.com> - 3.0-1
- Update to 3.0

* Thu Aug 27 2026 Tomas Bzatek <tbzatek@redhat.com> - 3.0~rc2-1
- Update to 3.0-rc2

* Wed Aug 19 2026 Michal Rábek <mrabek@redhat.com>
- Updated to upstream 3.0-rc1

* Tue Aug 18 2026 Tomas Bzatek <tbzatek@redhat.com> - 2.16-5
- Fix ignored interruption in format command (#2501829)

* Thu Jul 16 2026 Fedora Release Engineering <releng@fedoraproject.org> - 2.16-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_45_Mass_Rebuild

* Fri Jun 12 2026 Yaakov Selkowitz <yselkowi@redhat.com> - 2.16-3
- Rebuilt for openssl 4.0

* Fri Jan 16 2026 Fedora Release Engineering <releng@fedoraproject.org> - 2.16-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_44_Mass_Rebuild

* Thu Dec 04 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.16-1
- Update to 2.16

* Fri Aug 15 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.15-2
- Fix nvme-list JSON output compatibility
- Rename 71-nvme-hpe.rules to 71-nvmf-hpe.rules

* Fri Jul 25 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.15-1
- Update to 2.15

* Thu Jul 24 2025 Fedora Release Engineering <releng@fedoraproject.org> - 2.14-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_43_Mass_Rebuild

* Wed Jul 09 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.14-1
- Update to 2.14
- Disable Persistent Discovery Controllers by default

* Fri Apr 11 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.13-1
- Update to 2.13

* Mon Mar 17 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.12-1
- Update to 2.12

* Tue Feb 04 2025 Tomas Bzatek <tbzatek@redhat.com> - 2.11-3
- Add systemd units scriptlets
- Reload udevd after installing udev rules

* Fri Jan 17 2025 Fedora Release Engineering <releng@fedoraproject.org> - 2.11-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_42_Mass_Rebuild

* Thu Oct 31 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.11-1
- Update to 2.11

* Mon Aug 26 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.10.2-2
- Install NetworkManager override for nbft interfaces
- Rename reconnect NetworkManager hook to 99-nvme-nbft-connect.sh

* Mon Aug 05 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.10.2-1
- Update to 2.10.2

* Mon Aug 05 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.10-1
- Update to 2.10

* Thu Jul 18 2024 Fedora Release Engineering <releng@fedoraproject.org> - 2.9.1-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_41_Mass_Rebuild

* Mon Jun 03 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.9.1-2
- Install custom nvmf-connect-nbft.sh NetworkManager hook

* Fri May 03 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.9.1-1
- Update to 2.9.1

* Tue Apr 23 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.8-2
- Harden the systemd units

* Wed Feb 14 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.8-1
- Update to 2.8

* Fri Feb 09 2024 Tomas Bzatek <tbzatek@redhat.com> - 2.7.1-4
- Lower the verbosity of TP4126 hostnqn-hostid consistency checks

* Thu Jan 25 2024 Fedora Release Engineering <releng@fedoraproject.org> - 2.7.1-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_40_Mass_Rebuild

* Sun Jan 21 2024 Fedora Release Engineering <releng@fedoraproject.org> - 2.7.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_40_Mass_Rebuild

* Thu Dec 28 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.7.1-1
- Update to 2.7.1

* Fri Sep 29 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.6-1
- Update to 2.6

* Thu Aug 17 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.5-4
- Mark /etc/nvme/discovery.conf as (noreplace)

* Mon Aug 14 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.5-3
- Backport 'fabrics: Use corresponding hostid when hostnqn is generated'

* Thu Jul 20 2023 Fedora Release Engineering <releng@fedoraproject.org> - 2.5-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_39_Mass_Rebuild

* Tue Jul 04 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.5-1
- Update to 2.5

* Thu Apr 20 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.4-2
- Backport the NBFT support from git master

* Mon Apr 03 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.4-1
- Update to 2.4

* Wed Feb 01 2023 Tomas Bzatek <tbzatek@redhat.com> - 2.3-1
- Update to 2.3

* Thu Jan 19 2023 Fedora Release Engineering <releng@fedoraproject.org> - 2.2.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_38_Mass_Rebuild

* Fri Nov 04 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.2.1-1
- Update to 2.2.1

* Tue Nov 01 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.2-1
- Update to 2.2

* Fri Aug 19 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.1.2-1
- Update to 2.1.2

* Fri Aug 05 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.1.1-1
- Update to 2.1.1

* Fri Jul 22 2022 Fedora Release Engineering <releng@fedoraproject.org> - 2.1~rc0-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_37_Mass_Rebuild

* Fri Jul 15 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.1~rc0-1
- Update to 2.1-rc0
- Drop the hostnqn generate scriptlet (#2065886)

* Mon Apr 11 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.0-1
- Update to 2.0

* Mon Apr 04 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.0~rc8-1
- Update to 2.0-rc8
- Added scriptlet to generate /etc/nvme/hostnqn and hostid files (#2065886)

* Tue Mar 15 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.0~rc6-1
- Update to 2.0-rc6

* Fri Mar 04 2022 Tomas Bzatek <tbzatek@redhat.com> - 2.0~rc5-1
- Update to 2.0-rc5

* Thu Jan 20 2022 Fedora Release Engineering <releng@fedoraproject.org> - 1.11.1-5
- Rebuilt for https://fedoraproject.org/wiki/Fedora_36_Mass_Rebuild

* Thu Jul 22 2021 Fedora Release Engineering <releng@fedoraproject.org> - 1.11.1-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_35_Mass_Rebuild

* Tue Jan 26 2021 Fedora Release Engineering <releng@fedoraproject.org> - 1.11.1-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_34_Mass_Rebuild

* Tue Jul 28 2020 Fedora Release Engineering <releng@fedoraproject.org> - 1.11.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_33_Mass_Rebuild

* Sat Apr 25 2020 luto@kernel.org - 1.11.1-1
- Update to 1.11

* Thu Mar 19 2020 luto@kernel.org - 1.10.1-1
- Update to 1.10.1

* Wed Jan 29 2020 Fedora Release Engineering <releng@fedoraproject.org> - 1.9-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_32_Mass_Rebuild

* Wed Oct 02 2019 luto@kernel.org - 1.9-1
- Update to 1.9
- Certain fabric functionality may not work yet due to missing dracut
  support and missing hostid and hostnqn configuration.

* Thu Jul 25 2019 Fedora Release Engineering <releng@fedoraproject.org> - 1.8.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_31_Mass_Rebuild

* Mon Apr 15 2019 luto@kernel.org - 1.8.1-1
- Update to 1.8.1-1.
- Remove a build hack.

* Sun Feb 24 2019 luto@kernel.org - 1.7-2
- Create /etc/nvme

* Sun Feb 24 2019 luto@kernel.org - 1.7-1
- Bump to 1.7
- Clean up some trivial rpmlint complaints

* Fri Feb 01 2019 Fedora Release Engineering <releng@fedoraproject.org> - 1.6-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_30_Mass_Rebuild

* Tue Jul 24 2018 luto@kernel.org - 1.6-1
- Update to 1.6

* Fri Jul 13 2018 Fedora Release Engineering <releng@fedoraproject.org> - 1.4-5
- Rebuilt for https://fedoraproject.org/wiki/Fedora_29_Mass_Rebuild

* Thu Feb 08 2018 Fedora Release Engineering <releng@fedoraproject.org> - 1.4-4
- Rebuilt for https://fedoraproject.org/wiki/Fedora_28_Mass_Rebuild

* Wed Nov 22 2017 luto@kernel.org - 1.4-1
- Update to 1.4

* Thu Aug 03 2017 Fedora Release Engineering <releng@fedoraproject.org> - 1.3-3
- Rebuilt for https://fedoraproject.org/wiki/Fedora_27_Binutils_Mass_Rebuild

* Thu Jul 27 2017 Fedora Release Engineering <releng@fedoraproject.org> - 1.3-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_27_Mass_Rebuild

* Mon May 22 2017 luto@kernel.org - 1.3-1
- Update to 1.3

* Wed Apr 19 2017 luto@kernel.org - 1.2-2
- Update to 1.2
- 1.2-1 never existed

* Sat Feb 11 2017 Fedora Release Engineering <releng@fedoraproject.org> - 1.1-2
- Rebuilt for https://fedoraproject.org/wiki/Fedora_26_Mass_Rebuild

* Wed Feb 01 2017 luto@kernel.org - 1.1-1
- Update to 1.1

* Sun Nov 20 2016 luto@kernel.org - 1.0-1
- Update to 1.0

* Mon Oct 31 2016 luto@kernel.org - 0.9-1
- Update to 0.9

* Thu Jun 30 2016 luto@kernel.org - 0.8-1
- Update to 0.8

* Tue May 31 2016 luto@kernel.org - 0.7-1
- Update to 0.7

* Fri Mar 18 2016 luto@kernel.org - 0.5-1
- Update to 0.5

* Sun Mar 06 2016 luto@kernel.org - 0.4-1
- Update to 0.4

* Thu Feb 04 2016 Fedora Release Engineering <releng@fedoraproject.org> - 0.2-3.20160112gitbdbb4da
- Rebuilt for https://fedoraproject.org/wiki/Fedora_24_Mass_Rebuild

* Wed Jan 20 2016 luto@kernel.org - 0.2-2.20160112gitbdbb4da
- Update to new upstream commit, fixing #49.  "nvme list" now works.

* Wed Jan 13 2016 luto@kernel.org - 0.2-1.20160112gitde3e0f1
- Initial import.
