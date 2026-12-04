#!/bin/make
# SPDX-License-Identifier: GPL-3.0+
# Copyright (C) 2025 Michal Rábek <mrabek@redhat.com> All rights reserved.

# Several targets below declare '.ONESHELL: <target>', but .ONESHELL is not
# scoped per-target: declaring it anywhere makes every recipe in this file
# run as a single shell script. Without -e, a failing command mid-recipe
# doesn't stop the recipe, so make only sees the exit status of the last
# command. Force errexit/pipefail so failures actually abort and propagate.
SHELL := bash
.SHELLFLAGS := -eo pipefail -c

VMNAME := $(shell basename $$PWD)
DRIVE_CAP ?= 70G
QEMU_ARGS ?= ""
USE_COPR ?=
VNC_DISPLAY ?=
export VNC_DISPLAY
METHOD ?= auto
INPUT_ISO ?= $(shell source ../vm-lib/common.sh &>/dev/null && find_iso &>/dev/null && echo $$ISO_FILE)

ifeq ($(METHOD),auto)
    ISO ?= boot.iso
else ifeq ($(METHOD),manual)
	ISO = $(INPUT_ISO)
    ifndef ISO
        $(error 'ISO' must contain an ISO file path when METHOD="manual"!)
    endif
else
    $(error 'METHOD' must be either "auto" or "manual!")
endif

SETUP_SCRIPT := vm.sh

ifneq ($(VNC_DISPLAY),)
    _DISPLAY_ARGS := --vnc
else
    _DISPLAY_ARGS :=
endif

.ONESHELL: help
.PHONY: help
help:
	source ../defaults.sh
	@echo "Host VM Makefile - Manage NVMe/TCP boot test host VM"
	@echo ""
	@echo "Main targets:"
	@echo "  help            Show this help message"
	@echo "  iso             Download an OS ISO image for this VM"
	@echo "  setup           Configure EDK2 boot attempts for network boot."
	@echo "                  If eficonfig/config has new changes, this syncs vm_vars.fd"
	@echo "  install-local   Install OS to local boot disk"
	@echo "  start-local     Start VM from local boot disk"
	@echo "  install-remote  Install OS to remote NVMe/TCP disk w/out efidisk"
	@echo "  install-efidisk Install OS to remote NVMe/TCP disk with efidisk"
	@echo "  start-remote    Start VM from remote NVMe/TCP disk"
	@echo "  start-tcpdump   Start a tcpdump that collects all TCP traffic from $${TARGET_V4_CIDR2}:$${SUBSYS_PORT}"
	@echo "  stop-tcpdump    Stop the background tcpdump process"
	@echo "  enter           Open an SSH connection to the VM in the current terminal window."
	@echo "  xterm           Open an SSH connection to the VM in an xterm window."
	@echo "                  ./netsetup.sh MUST be run first! The login is passwordless."
	@echo "  kill            Kill all $(VMNAME) instances"
	@echo "  config          Run the interactive setup of the boot attempt configuration"
	@echo "  reconfig        Re-run the interactive setup of the boot attempt configuration"
	@echo "                  This WILL update vm_vars.fd!"
	@echo "  clean-config    Remove the boot attempt configuration file"
	@echo "  clean           Remove all VM disk images and temporary files"
	@echo ""
	@echo "Disk and configuration targets:"
	@echo "  disks/boot.qcow2      Create an empty boot disk image ($(DRIVE_CAP))"
	@echo "  boot.iso              Create a custom ISO with embedded Kickstart config"
	@echo "  efidisk               Create EFI disk with NBFT configuration (this target is interactive)"
	@echo "  anaconda-ks.cfg       Generate Anaconda kickstart from template"
	@echo ""
	@echo "Configuration variables:"
	@echo "  DRIVE_CAP     Disk capacity (default: $(DRIVE_CAP))"
	@echo "  VNC_DISPLAY   VNC display number (forces VNC mode, e.g., VNC_DISPLAY=1)"
	@echo "  QEMU_ARGS     Additional QEMU arguments"
	@echo "  USE_COPR      Enable the Copr repository with NVMe/TCP boot packages (e.g., USE_COPR=1)"
	@echo "  ISO           Path to a .iso to be used for OS installation"
	@echo ""
	@echo "Examples:"
	@echo "  make install-local                  # Install to local disk"
	@echo "  make setup                          # Configure NBFT for network boot"
	@echo "  make install-remote                 # Install to remote NVMe/TCP disk"
	@echo "  make start-remote                   # Boot from remote NVMe/TCP disk"
	@echo "  make DRIVE_CAP=100G install-local   # Install with 100GB disk"
	@echo "  make install-efidisk                # Boot from efidisk to program boot attempts"
	@echo "  make VNC_DISPLAY=1 start-remote     # Start with VNC on display :1"
	@echo ""

.PHONY: setup
setup: vm_vars.fd .build/hostid

.PHONY: start-local
start-local: disks/boot.qcow2 $(SETUP_SCRIPT)
	@source ../vm-lib/colors.sh && \
		if pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null; then \
			echo -e "$${YELLOW}WARNING$${NC} $(VMNAME) is already running"; \
		fi
	bash ./$(SETUP_SCRIPT) $(_DISPLAY_ARGS) start local -- $(QEMU_ARGS)

.PHONY: install-local
install-local: iso disks/boot.qcow2 $(ISO)
	@source ../vm-lib/colors.sh && \
		if pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null; then \
			echo -e "$${YELLOW}WARNING$${NC} $(VMNAME) is already running"; \
		fi
	bash ./$(SETUP_SCRIPT) -i $(ISO) $(_DISPLAY_ARGS) install local -- $(QEMU_ARGS)

.PHONY: install-remote
install-remote: iso $(ISO)
	@source ../vm-lib/colors.sh && \
		if pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null; then \
			echo -e "$${YELLOW}WARNING$${NC} $(VMNAME) is already running"; \
		fi
	bash ./$(SETUP_SCRIPT) -i $(ISO) $(_DISPLAY_ARGS) install remote -- $(QEMU_ARGS)

.PHONY: install-efidisk
install-efidisk: iso $(ISO) efidisk
	@source ../vm-lib/colors.sh && \
		if pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null; then \
			echo -e "$${YELLOW}WARNING$${NC} $(VMNAME) is already running"; \
		fi
	bash ./$(SETUP_SCRIPT) nbft-setup $(_DISPLAY_ARGS)

.PHONY: start-remote
start-remote:
	@source ../vm-lib/colors.sh && \
		if pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null; then \
			echo -e "$${YELLOW}WARNING$${NC} $(VMNAME) is already running"; \
		fi
	bash ./$(SETUP_SCRIPT) $(_DISPLAY_ARGS) start remote -- $(QEMU_ARGS)

.PHONY: enter
.ONESHELL: enter
.SILENT: enter
enter:
	source ../defaults.sh

	if [ ! -f .ip ] ; then
		echo "./.ip lock file not found!" >&2
		echo "Run ./netsetup.sh" >&2
		exit 1
	fi

	ip_addr="$$(cat $$PWD/.ip)"
	if [ "$$ip_addr" = "localhost" ] ; then
		ip_addr=$${ip_addr}:$${HOST_PORT}
	fi
	@echo "ssh -i $$(realpath $$PWD/../.ssh/id_ecdsa) ssh://root@$${ip_addr}"
	ssh -i $$(realpath $$PWD/../.ssh/id_ecdsa) ssh://root@$${ip_addr}

.PHONY: xterm
.ONESHELL: xterm
.SILENT: xterm
xterm:
	source ../defaults.sh

	if [ ! -f .ip ] ; then
		echo "./.ip lock file not found!" >&2
		echo "Run ./netsetup.sh" >&2
		exit 1
	fi

	ip_addr="$$(cat $$PWD/.ip)"
	if [ "$$ip_addr" = "localhost" ] ; then
		ip_addr=$${ip_addr}:$${HOST_PORT}
	fi

	@echo "xterm -e ssh -Y -A -i $$(realpath $$PWD/../.ssh/id_ecdsa) ssh://root@$${ip_addr}"
	xterm -T host-vm -n host-vm -sl 2048 -sb -e ssh -Y -A -i $$(realpath $$PWD/../.ssh/id_ecdsa) ssh://root@$${ip_addr} &


.PHONY: iso
.ONESHELL: iso
iso: .diso
	@old=$$(cat .diso 2>/dev/null); old_mtime=$$(stat -c %Y .diso 2>/dev/null)
	old_copr=$$(cat .use_copr 2>/dev/null)
	new=$$(cat .diso 2>/dev/null)
	new_copr=$$(cat .use_copr 2>/dev/null)
	if [ "$$old" = "$$new" ] && [ -n "$$old_mtime" ]; then touch -d @$$old_mtime .diso; fi
	if [ "$$old_copr" != "$$new_copr" ]; then rm -f boot.iso; fi

.PHONY: .diso
.diso:
	@source ../defaults.sh && export MIRROR_CENTOS MIRROR_FEDORA MIRROR_OPENSUSE MIRROR_UBUNTU && python3 ../iso_selector.py

disks/%.qcow2:
	mkdir -p disks
	qemu-img create -f qcow2 $@ $(DRIVE_CAP)

.ONESHELL: eficonfig/config
.SILENT: eficonfig/config
eficonfig/config: eficonfig/config.in eficonfig/config2.in
# Copy the skeleton
	cat $< > $@
	source ../defaults.sh
	source ../vm-lib/colors.sh
	source ../vm-lib/common.sh
	if has_router; then
		source ../router/addresses.sh
	fi

	sed -i "s/HOSTNQN/$$HOSTNQN/" $@
	sed -i "s/HOSTID/$$HOSTID/" $@
	echo -e "host-vm host NQN: $$HOSTNQN$${NC}"
	echo -e "host-vm host ID:  $$HOSTID$${NC}"
	echo ""

# Function to configure a boot attempt
	configure_attempt() {
		local num=$$1
		local mac_default=$$2
		local ip_default=$$3
		local target_default=$$4
		local mask_default=$$5
		local gw_default=$$6
		if [ $$num -gt 1 ]; then
			echo ""
			while true; do
				read -p "Configure boot attempt number $$num? (y/n): " ANSWER
				if [ "$$ANSWER" = "y" ]; then
					break
				elif [ "$$ANSWER" = "n" ]; then
					return 1
				fi
			done
		fi
		echo "=== Configuring Boot Attempt $$num ==="
		if [ "$$num" != "1" ]; then
			cat eficonfig/config2.in >> $@
			sed -i "s/AttemptX/Attempt$$num/" $@
		fi
		if [ -n "$$mac_default" ]; then
			read -p "MAC address (default: $$mac_default): " INPUT_MAC
			INPUT_MAC=$${INPUT_MAC:-$$mac_default}
		else
			read -p "MAC address: " INPUT_MAC
		fi
		sed -i "s/HOST_MAC/$$INPUT_MAC/" $@
		local USE_DHCP=0
		while true; do
			read -p "Use DHCP for host addressing? (y/n, default: n): " DHCP_ANSWER
			DHCP_ANSWER=$${DHCP_ANSWER:-n}
			if [ "$$DHCP_ANSWER" = "y" ]; then
				USE_DHCP=1
				break
			elif [ "$$DHCP_ANSWER" = "n" ]; then
				break
			fi
		done
		if [ "$$USE_DHCP" = "1" ]; then
			sed -i "s/HOST_DHCP/TRUE/" $@
			sed -i "s/HOST_IP/0.0.0.0/" $@
			sed -i "s/SUBNET_MASK/0.0.0.0/" $@
			sed -i "s/HOSTGW_IP/0.0.0.0/" $@
		else
			sed -i "s/HOST_DHCP/FALSE/" $@
			if [ -n "$$ip_default" ]; then
				read -p "Host IP address (default: $$ip_default): " INPUT_IP
				INPUT_IP=$${INPUT_IP:-$$ip_default}
			else
				read -p "Host IP address: " INPUT_IP
			fi
			sed -i "s/HOST_IP/$$INPUT_IP/" $@
			sed -i "s/HOSTGW_IP/$${gw_default:-0.0.0.0}/" $@
			while true; do
				read -p "Subnet mask (CIDR bits 1-31 or dotted decimal, default: $$mask_default): " INPUT_MASK
				INPUT_MASK=$${INPUT_MASK:-$$mask_default}
				if source ../vm-lib/common.sh && validate_subnet_mask "$$INPUT_MASK"; then
					INPUT_MASK=$$(normalize_subnet_mask "$$INPUT_MASK")
					break
				fi
				echo "Error: Invalid subnet mask. Enter CIDR bit count (1-31) or dotted decimal (e.g., 255.255.255.0)."
			done
			sed -i "s/SUBNET_MASK/$$INPUT_MASK/" $@
		fi
		local USE_TARGET_DHCP=0
		while true; do
			read -p "Get NVMe/TCP target info from DHCP? (y/n, default: n): " TARGET_DHCP_ANSWER
			TARGET_DHCP_ANSWER=$${TARGET_DHCP_ANSWER:-n}
			if [ "$$TARGET_DHCP_ANSWER" = "y" ]; then
				USE_TARGET_DHCP=1
				break
			elif [ "$$TARGET_DHCP_ANSWER" = "n" ]; then
				break
			fi
		done
		if [ "$$USE_TARGET_DHCP" = "1" ]; then
			sed -i "s/TARGET_DHCP/TRUE/" $@
			sed -i "s/TARGET_IP/0.0.0.0/" $@
		else
			sed -i "s/TARGET_DHCP/FALSE/" $@
			if [ -n "$$target_default" ]; then
				read -p "Target IP address (default: $$target_default): " INPUT_TARGET
				INPUT_TARGET=$${INPUT_TARGET:-$$target_default}
			else
				read -p "Target IP address: " INPUT_TARGET
			fi
			sed -i "s/TARGET_IP/$$INPUT_TARGET/" $@
		fi
		read -p "Port number (default: $$SUBSYS_PORT): " INPUT_PORT
		INPUT_PORT=$${INPUT_PORT:-$$SUBSYS_PORT}
		sed -i "s/TARGET_PORT/$$INPUT_PORT/" $@
		if [ "$$USE_TARGET_DHCP" = "1" ]; then
			sed -i "s/SUBNQN//" $@
		else
			while true; do
				read -p "Use discovery NQN? (y/n): " DISCOVERY
				if [ "$$DISCOVERY" = "y" ]; then
					NQN_VALUE="nqn.2014-08.org.nvmexpress.discovery"
					break
				elif [ "$$DISCOVERY" = "n" ]; then
					read -p "Subsystem NQN (default: $$SUBNQN): " INPUT_NQN
					NQN_VALUE=$${INPUT_NQN:-$$SUBNQN}
					break
				fi
			done
			sed -i "s/SUBNQN/$$NQN_VALUE/" $@
		fi
		return 0
	}

# Configure boot attempts
	split_cidr $$TARGET_V4_CIDR2 TARGET_IP2 MASK2
	split_cidr $$TARGET_V4_CIDR3 TARGET_IP3 MASK3
	split_cidr $$HOST_V4_CIDR2   HOST_IP2   MASK
	split_cidr $$HOST_V4_CIDR3   HOST_IP3   MASK

	-configure_attempt 1 "$$HOST_MAC2" "$$HOST_IP2" "$$TARGET_IP2" "$$MASK2" "$$ROUTER_TO_HOST_V4_IP2" && \
	configure_attempt 2 "$$HOST_MAC3" "$$HOST_IP3" "$$TARGET_IP3" "$$MASK3" "$$ROUTER_TO_HOST_V4_IP3" && \
	configure_attempt 3 "" "" "" && \
	configure_attempt 4 "" "" ""

	read -p "Connection timeout (default: 10000): " TIMEOUT
	TIMEOUT=$${TIMEOUT:-10000}
	sed -i "s/TIMEOUT/$$TIMEOUT/" $@

	@echo ""
	@echo "EFI Configuration file created successfully"
	@echo ""

efidisk: efidisk.in eficonfig/startup.nsh eficonfig/VConfig.efi eficonfig/NvmeOfCli.efi eficonfig/config .build/hostid
	@echo "efidisk: copy vm_vars.fd"
# Tolerate a missing or non-empty leftover efi/ dir without masking later failures
	[ -d efi ] && rmdir efi || true
	cp -f ../ISO/OVMF_VARS.fd vm_vars.fd
	cp -v efidisk.in efidisk

	sudo losetup -D loop1
	sudo losetup -P loop1 $$PWD/efidisk
	sudo mkfs.vfat /dev/loop1p1
	sudo losetup -D loop1

	mkdir -p efi
	sudo mount -t vfat -o loop,offset=1048576 $$PWD/efidisk $$PWD/efi
	sudo mkdir -p $$PWD/efi/EFI/BOOT
	sudo cp -v $$PWD/eficonfig/startup.nsh $$PWD/efi/EFI/BOOT
	sudo cp -v $$PWD/eficonfig/NvmeOfCli.efi $$PWD/efi/EFI/BOOT
	sudo cp -v $$PWD/eficonfig/VConfig.efi $$PWD/efi/EFI/BOOT
	sudo cp -v $$PWD/eficonfig/config $$PWD/efi/EFI/BOOT
	sudo umount $$PWD/efi
	rmdir efi

.PHONY: vm_vars.fd
vm_vars.fd: eficonfig/config nvmeof-utils/ovmf_vars_set
	@echo "vm_vars.fd: copy vm_vars.fd"
	cp --remove-destination ../ISO/OVMF_VARS.fd $@
	./nvmeof-utils/ovmf_vars_set $@ $<

nvmeof-utils/ovmf_vars_set: nvmeof-utils/ovmf_vars_set.c
	make -C $$(dirname $@)

.ONESHELL: .build/hostid
.build/hostid: ../defaults.sh
	source $<
	mkdir -p .build
	echo "$$HOSTID" > $@

.build/discovery.conf:
	./gen_discovery_conf.py

# Simply embed the anaconda kickstart file into the ISO
boot.iso: .diso anaconda-ks.cfg ../vm-lib/common.sh
	rm -f $@
# A custom ISO (.raw_iso, written by the ISO selector) is used as-is: no
# Kickstart injection, no repacking. Just point boot.iso at the original file.
	if [ "$$(cat .raw_iso 2>/dev/null)" = "1" ]; then
		echo "Custom ISO: using $(INPUT_ISO) unmodified"
		ln -sfn "$(INPUT_ISO)" $@
		exit 0
	fi
	cp anaconda-ks.cfg .anaconda-ks.cfg.tmp
	@if [ "$$(cat .use_copr 2>/dev/null)" = "1" ] || [ -n "$(USE_COPR)" ]; then \
		sed -i 's/^# \(repo --name="copr-nvme".*\)/\1/' .anaconda-ks.cfg.tmp; \
		sed -i 's/^# \(libnvme3\)/\1/' .anaconda-ks.cfg.tmp; fi
	sudo mkksiso --ks .anaconda-ks.cfg.tmp --cmdline "inst.sshd" $(INPUT_ISO) $@
	# rm -f .anaconda-ks.cfg.tmp

anaconda-ks.cfg: anaconda-ks.cfg.template ../defaults.sh $(wildcard ../.env)
	@source ../defaults.sh
# A custom ISO is booted unmodified, so no Kickstart is needed. Leave $@
# uncreated, so that it is generated once a regular ISO is selected again.
	@if [ "$$(cat .raw_iso 2>/dev/null)" = "1" ]; then \
		echo "Custom ISO: skipping Kickstart generation"; exit 0; fi
	read -p "Enter a root password for the host-vm: " -s PASSWORD; echo
	sed -e "s|<ROOT_PASSWD>|$$(openssl passwd -1 -stdin <<< $$PASSWORD)|" \
	    -e "s|<COPR_USER>|$$COPR_USER|" \
	    -e "s|<COPR_PROJECT>|$$COPR_PROJECT|" $< > $@

.PHONY: clean-config
clean-config:
	-rm -f eficonfig/config

.PHONY: reconfig
reconfig: clean-config setup

.PHONY: config
config: reconfig

.PHONY: start-tcpdump
.ONESHELL: start-tcpdump
start-tcpdump:
	@source ../defaults.sh
	@source ../vm-lib/common.sh
	@split_cidr $$TARGET_V4_CIDR2 TARGET_IP2 MASK2
	@read -p "Target IP address (default: $${TARGET_IP2}): " INPUT_TARGET
	@INPUT_TARGET=$${INPUT_TARGET:-$$TARGET_IP2}
	@read -p "Target IP port (default: $${SUBSYS_PORT}): " INPUT_PORT
	@INPUT_PORT=$${INPUT_PORT:-$$SUBSYS_PORT}
	@echo "sudo tcpdump -ni any host $${INPUT_TARGET} and port $${INPUT_PORT} -s 0 -w $${INPUT_TARGET}-$${INPUT_PORT}.pcap"
	sudo tcpdump -ni any host $${INPUT_TARGET} and port $${INPUT_PORT} -s 0 -w $${INPUT_TARGET}-$${INPUT_PORT}.pcap &

.PHONY: stop-tcpdump
stop-tcpdump:
	@if [ -n "$$(pgrep -f '[t]cpdump -ni any')" ] ; then \
		sudo kill -SIGHUP $$(pgrep -f '[t]cpdump -ni any') ; \
	else \
		echo "No tcpdump process found" ; \
	fi

.PHONY: clean
clean: clean-config
	-rm -f disks/*.qcow2
	-rm -f boot.iso
	-rm -f *.log
	-rm -rf .build
	-rm -f .net*
	-rm -f .ip
	-rm -f .use_copr
	-rm -f .raw_iso
	-rm -f anaconda-ks.cfg
	-rm -f .anaconda-ks.cfg.tmp
	-rm -f efidisk
	-rm -f bootlog
	-rm -f .durl .diso

.PHONY: is-running
is-running:
	@pgrep -f "[q]emu-system-x86.*$(VMNAME)" > /dev/null && echo "YES" || echo "NO"

# We put q in [] to prevent 'kill' from killing its parent shell process
.PHONY: kill
kill:
	@if [ -n "$$(pgrep -f "[q]emu-system-x86.*$(VMNAME)")" ] ; then \
		kill $$(pgrep -f "[q]emu-system-x86.*$(VMNAME)") ; \
	fi

