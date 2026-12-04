#!/bin/bash
# SPDX-License-Identifier: GPL-3.0+
# Copyright (C) 2023 John Meneghini <jmeneghi@redhat.com> All rights reserved.
#
# Global variables
#

# shellcheck disable=SC1091
_DEFAULTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -z "$_DEFAULTS_SKIP_ENV" ] && [ -f "$_DEFAULTS_DIR/.env" ] && . "$_DEFAULTS_DIR/.env"
unset _DEFAULTS_DIR

COPR_PROJECT="${COPR_PROJECT:-NBFT}"
COPR_USER="${COPR_USER:-johnmeneghini}"

# These are the system UUID, Host NQN and Host ID for the target-vm
# The TARGET_SYS_UUID is generated with TARGET_SYS_UUID="$(uuidgen)"
TARGET_SYS_UUID="${TARGET_SYS_UUID:-a53caec2-eb2d-4bca-819e-f2bbfb10e1fa}"
TARGETNQN="nqn.2014-08.org.nvmexpress:uuid:$TARGET_SYS_UUID"

# These are the system UUID, Host NQN and Host ID for the host-vm
# This HostNQN appears in the target-vm/tcp.json file and in the host-vm/discover_target.sh file
# The HOST_SYS_UUID is generated with HOST_SYS_UUID="$(uuidgen)"
HOST_SYS_UUID="${HOST_SYS_UUID:-f8131bac-cdef-4165-866b-5998c1e67890}"
HOSTNQN="nqn.2014-08.org.nvmexpress:uuid:$HOST_SYS_UUID"
HOSTID="$HOST_SYS_UUID"

# These are the Namespace identifiers and Subsystem NQN for the Linux Ctrl soft target.
# See the target-vm/tcp.json.in file for more information.
SUBNQN="${SUBNQN:-nqn.2014-08.org.nvmexpress:uuid:0c468c4d-a385-47e0-8299-6e95051277db}"
NSNGUID="${NSNGUID:-ace42e00-1510-2fce-2ee4-ac0000000001}"
NSUUID="${NSUUID:-bee9c2b7-1761-44b5-a4e6-0f690498a94b}"
SUBSYS_PORT="${SUBSYS_PORT:-4420}"

QEMU_NETDEV="${QEMU_NETDEV:-rtl8139}"

# Serial numbers for nvme disks, used by target-vm/install.sh
# Generated with SN=$(hexdump -vn8 -e'4/4 "%08X" 1 "\n"' /dev/urandom)
# The generate_serial_number() function from vm-lib/common.sh does just this

SN0='7E1250DCD4B0A268'
SN1='3A44B3E2177CA6D9'
SN2='97A28D5D3ECDE7F2'
SN3='2AF557665E8B11C0'
SN4='5B36AC547362E851'

BRIDGE0_NAME="${BRIDGE0_NAME:-br0}"
BRIDGE1_NAME="${BRIDGE1_NAME:-virbr1}"
BRIDGE2_NAME="${BRIDGE2_NAME:-virbr2}"

VIRT_TARGET_BRIDGE_NAME0="${VIRT_TARGET_BRIDGE_NAME0:-virbr_target0}"
VIRT_TARGET_BRIDGE_NAME1="${VIRT_TARGET_BRIDGE_NAME1:-virbr_target1}"
VIRT_TARGET_BRIDGE_NAME2="${VIRT_TARGET_BRIDGE_NAME2:-virbr_target2}"

VIRT_HOST_BRIDGE_NAME0="${VIRT_HOST_BRIDGE_NAME0:-virbr_host0}"
VIRT_HOST_BRIDGE_NAME1="${VIRT_HOST_BRIDGE_NAME1:-virbr_host1}"
VIRT_HOST_BRIDGE_NAME2="${VIRT_HOST_BRIDGE_NAME2:-virbr_host2}"

# Note that TARGET_MAC1 and HOST_MAC1 are used with DHCP and must be unique to
# your testbed.  Use the ./gen_macaddr.py script and replace these values
# for your testbed.
#
# All MAC and IP address variables can be overridden by setting them as
# environment variables before sourcing this file.

TARGET_MAC1="${TARGET_MAC1:-00:16:3E:36:38:90}"
HOST_MAC1="${HOST_MAC1:-00:16:3E:3E:3A:3E}"

# The Following MAC and IP addresses are static and only used on the private
# $BRIDGE1_NAME and $BRIDGE2_NAME networks.  These can all be safely left and unchanged.

TARGET_PORT="${TARGET_PORT:-5555}"
HOST_PORT="${HOST_PORT:-5556}"

TARGET_MAC2="${TARGET_MAC2:-EA:EB:D3:56:89:56}"
TARGET_MAC3="${TARGET_MAC3:-EA:EB:D3:57:89:57}"
HOST_MAC2="${HOST_MAC2:-EA:EB:D3:58:89:58}"
HOST_MAC3="${HOST_MAC3:-EA:EB:D3:59:89:59}"

TARGET_V4_CIDR2="${TARGET_V4_CIDR2:-192.168.101.20/24}"
TARGET_V4_CIDR3="${TARGET_V4_CIDR3:-192.168.110.20/24}"

HOST_V4_CIDR2="${HOST_V4_CIDR2:-192.168.101.30/24}"
HOST_V4_CIDR3="${HOST_V4_CIDR3:-192.168.110.30/24}"

HOSTGW_V4_CIDR2="${HOSTGW_V4_CIDR2:-192.168.101.1/24}"
HOSTGW_V4_CIDR3="${HOSTGW_V4_CIDR3:-192.168.110.1/24}"

LOCAL_HOST_VM_USE_NBFT="${LOCAL_HOST_VM_USE_NBFT:-false}"

# See "WORKAROUND_NBFT_STATIC_ROUTING_BUG" in README.md. Set to 0 to disable,
# e.g. when verifying a fix for the underlying OS bug.
WORKAROUND_NBFT_STATIC_ROUTING_BUG="${WORKAROUND_NBFT_STATIC_ROUTING_BUG:-1}"

MIRROR_CENTOS="${MIRROR_CENTOS:-https://mirror.stream.centos.org/10-stream/BaseOS/x86_64/iso/}"
MIRROR_FEDORA="${MIRROR_FEDORA:-https://download.fedoraproject.org/pub/fedora/linux/}"
MIRROR_OPENSUSE="${MIRROR_OPENSUSE:-https://download.opensuse.org/distribution/leap/16.1/offline/}"
MIRROR_UBUNTU="${MIRROR_UBUNTU:-https://releases.ubuntu.com/26.10/}"

EDK2_REPO_URL="${EDK2_REPO_URL:-https://github.com/timberland-sig/edk2.git}"
#EDK2_REPO_BRANCH="${EDK2_REPO_BRANCH:-rel/timberland_1_0_1}"
#EDK2_REPO_BRANCH="${EDK2_REPO_BRANCH:-timberland_1_0_1-john-nospdk}"
#EDK2_REPO_BRANCH="${EDK2_REPO_BRANCH:-timberland_main}"
EDK2_REPO_BRANCH="${EDK2_REPO_BRANCH:-timberland_devel_103}"

#OVMF_ZIP="timberland-ovmf-release-edk2-stable201903-4950-g72976af.zip"
#OVMF_ZIP="timberland-ovmf-release-edk2-stable202605-46-g4e9e9e6.zip"
#OVMF_ZIP="timberland-ovmf-release-edk2-stable202605-86-g106f7dd.zip"
OVMF_ZIP="timberland-ovmf-release-edk2-stable202605-89-ge721658.zip"

#OVMF_URL="https://github.com/timberland-sig/edk2/releases/download/release-edk2-stable201903-4950-g72976af/"
#OVMF_URL="https://github.com/timberland-sig/edk2/releases/download/release-edk2-stable202605-46-g4e9e9e6/"
#OVMF_URL="https://github.com/timberland-sig/edk2/releases/download/release-edk2-stable202605-86-g106f7dd/"
OVMF_URL="https://github.com/timberland-sig/edk2/releases/download/release-edk2-stable202605-89-ge721658/"
