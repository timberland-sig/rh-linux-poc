#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0+
# Copyright (C) 2023 John Meneghini <jmeneghi@redhat.com> All rights reserved.
#
# vim: set tabstop=4 shiftwidth=4 expandtab :
#

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
#echo "DIR = $DIR"
. $DIR/defaults.sh

# Configuraiton
MODES="quickstart|user|devel|devel_ssh|env|virt|qemu|edk2|edk2_zip|net|router"
MODE="user"

set -e

display_help() {
        echo
        echo " Usage: ${0##*/} [-h] <$MODES>"
        echo
        echo "  -h            : display this help"
        echo ""
        echo "  quickstart    : runs user, virt, net, edk2_zip"
        echo "  user          : setup basic user environment (default)"
        echo "  devel         : setup development environment https"
        echo "  devel_ssh     : setup development environment with ssh"
        echo "  env           : initialize the .env environment"
        echo "  virt          : install qemu-kvm environment "
        echo "  qemu          : clone upstream qemu and install"
        echo "  edk2_zip      : install lastest timberland-sig edk2 release"
        echo "  edk2          : git clone timberland-sig edk2 repo"
        echo "                : - build and install artifacts in the host-vm directory"
        echo "  net           : configure network environment "
        echo "                : - script prompts for \"bridged\" primary interface."
        echo "                :   Enter \"none\" to skip primary interace reconfiguration."
        echo "  router [dynamic|static]"
        echo "                : configure the router (container) acting as a gateway"
        echo "                : between the host-vm and target-vm"
        echo "                : - dynamic: deploy DHCP server"
        echo "                : - static: skip DHCP server deployment (default)"
        echo ""
        echo " Examples: "
        echo "  Install qemu and configure hypervisor networks"
        echo "       ./${0##*/} user "
        echo "       ./${0##*/} qemu "
        echo "       ./${0##*/} net "
        echo ""
        exit 1
}

install_user() {
    echo " : Installing user environment"

    if [ ! -f .usr ]; then
        sudo dnf install -y vim git wget ethtool net-tools zip unzip nmcli sshpass NetworkManager \
            lorax-lmc-novirt pykickstart openssl make python3-pytest python3-jsonschema \
            python3 python3-blessed python3-paramiko python3-scp python3-dotenv xterm xorg-x11-xauth \
            tcpdump wireshark
        sudo dnf group install -y development-tools
        touch .usr
    else
        echo " : Nothing to do!"
    fi

    git submodule update --init host-vm/nvmeof-utils
}

install_devel_pkgs() {
    if [ ! -f .edk2pkgs ]; then
        sudo dnf install -y asciidoc audit-libs-devel binutils-devel elfutils-devel java-devel kabi-dw libcap-devel \
            libcap-ng-devel libmnl-devel llvm ncurses-devel newt-devel nss-tools numactl-devel pciutils-devel perl perl-generators \
            pesign python3-devel python3-docutils xmlto rpm-build yum-utils sg3_utils dwarves libbabeltrace-devel libbpf-devel openssl-devel \
            wget bison acpica-tools binutils gcc gcc-c++ asciidoctor keyutils-libs-devel meson cmake dbus-devel libuuid libuuid-devel \
            json-c-devel json-c json-c-doc clang openssl kmod-devel python3-sphinx python3-sphinx_rtd_theme swig \
            systemd-devel mock lorax tar gpg pciutils copr-cli nvme-cli nasm
        sudo usermod -a -G mock $USER
        touch .edk2pkgs
    fi
}

install_devel() {
    install_user
    if [ ! -f .devel ]; then
        echo " : Installing developer environment"

        install_devel_pkgs

        if [ ! -f ~/.gitconfig ]; then
            echo " : You must setup ~/.gitconfig"
            exit 1
        fi

        if [ ! -d ~/.ssh ]; then
            echo " : You must setup setup ~/.ssh"
            exit 1
        else
            rc=0
            ssh -o StrictHostKeyChecking=no -T git@github.com || rc=$?
            if [ $rc -ne 1 ]; then
                echo " : You must setup your ssh key for github.com"
                exit 1
            fi
        fi

        if [ ! -f ~/.config/copr ]; then
            echo " : You must setup setup ~/.config/copr"
            exit 1
        fi

        FOO="$(copr-cli whoami)"
        if [ -z "$FOO" ]; then
            echo " : No copr user found! "
            exit 1
        fi

        touch .devel
    fi

    git submodule update --init --recursive

}

install_devel_ssh() {
    install_devel
    git -C nvme_rpm/nvme-cli config url."ssh://git@github.com/timberland-sig".insteadOf https://github.com/timberland-sig
    git -C dracut_rpm/dracut-ng config url."ssh://git@github.com/timberland-sig".insteadOf https://github.com/timberland-sig
    git -C host-vm/nvmeof-utils config url."ssh://git@github.com/timberland-sig".insteadOf https://github.com/timberland-sig
    git -C redhat/rpms/nvme-cli config url."ssh://git@github.com/linux-nvme".insteadOf https://github.com/linux-nvme

    if [ -d edk2 ]; then
        git -C edk2/edk2 config url."ssh://git@github.com/timberland-sig".insteadOf https://github.com/timberland-sig
    fi
}

install_env() {
    if [ ! -f .macaddr ]; then

        if [ ! -f .env ]; then
            cp -fv .env.example .env
        fi

        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^HOST_MAC1.*/HOST_MAC1\=\"$FOO\"/" .env
            echo " : set HOST_MAC1 to $FOO"
        fi
        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^HOST_MAC2.*/HOST_MAC2\=\"$FOO\"/" .env
            echo " : set HOST_MAC2 to $FOO"
        fi
        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^HOST_MAC3.*/HOST_MAC3\=\"$FOO\"/" .env
            echo " : set HOST_MAC3 to $FOO"
        fi
        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^TARGET_MAC1.*/TARGET_MAC1\=\"$FOO\"/" .env
            echo " : set TARGET_MAC1 to $FOO"
        fi
        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^TARGET_MAC2.*/TARGET_MAC2\=\"$FOO\"/" .env
            echo " : set TARGET_MAC3 to $FOO"
        fi
        FOO="$(./gen_macaddr.py)"
        if [ -z "$FOO" ]; then
            echo " : gen_macaddr.py failed! "
            exit 1
        else
            sed -i "s/^TARGET_MAC3.*/TARGET_MAC3\=\"$FOO\"/" .env
            echo " : set TARGET_MAC3 to $FOO"
        fi

        FOO="$(uuidgen)"
        if [ -z "$FOO" ]; then
            echo " : uuidgen failed! "
            exit 1
        else
            sed -i "s/^HOST_SYS_UUID.*/HOST_SYS_UUID\=\"$FOO\"/" .env
            echo " : set HOST_SYS_UUID to $FOO"
        fi
        FOO="$(uuidgen)"
        if [ -z "$FOO" ]; then
            echo " : uuidgen failed! "
            exit 1
        else
            sed -i "s/^TARGET_SYS_UUID.*/TARGET_SYS_UUID\=\"$FOO\"/" .env
            echo " : set TARGET_SYS_UUID to $FOO"
        fi

        touch .macaddr
    else
            echo " : Nothing to do!"
    fi
}

install_network() {

    echo " : setup bridged network environment"

    source $DIR/vm-lib/common.sh

    bridge_iface --optional "$BRIDGE0_NAME" "$1" "$2"

    ip -h -c -o -br address show ${BRIDGE0_NAME} 2>/dev/null || true

    if ! nmcli dev show "$BRIDGE1_NAME" &>/dev/null ; then
	    bridge_iface "$BRIDGE1_NAME" "$3" "$4"
        ip -h -c -o -br address show "$BRIDGE1_NAME"
    fi

    if ! nmcli dev show "$BRIDGE2_NAME" &>/dev/null ; then
	    bridge_iface "$BRIDGE2_NAME" "$5" "$6"
        ip -h -c -o -br address show "$BRIDGE2_NAME"
    fi

    echo "Network interfaces configured!"

    # Make SSH key for password-less login
    make --makefile="$DIR/vm-lib/Makefile" .ssh/id_ecdsa
}

setup_router() {
	local router_mode="${1:-static}"
	echo " : creating virtual bridges"

	# Target <-> router bridges
	sudo nmcli conn add type bridge ifname "$VIRT_TARGET_BRIDGE_NAME0" con-name "$VIRT_TARGET_BRIDGE_NAME0" stp yes
	sudo nmcli conn add type bridge ifname "$VIRT_TARGET_BRIDGE_NAME1" con-name "$VIRT_TARGET_BRIDGE_NAME1" stp yes
	sudo nmcli conn add type bridge ifname "$VIRT_TARGET_BRIDGE_NAME2" con-name "$VIRT_TARGET_BRIDGE_NAME2" stp yes

	# Router <-> host bridges
	sudo nmcli conn add type bridge ifname "$VIRT_HOST_BRIDGE_NAME0" con-name "$VIRT_HOST_BRIDGE_NAME0" stp yes
	sudo nmcli conn add type bridge ifname "$VIRT_HOST_BRIDGE_NAME1" con-name "$VIRT_HOST_BRIDGE_NAME1" stp yes
	sudo nmcli conn add type bridge ifname "$VIRT_HOST_BRIDGE_NAME2" con-name "$VIRT_HOST_BRIDGE_NAME2" stp yes

	# Start the router
	make -C router start
    ( cd router && ./netsetup.sh "$router_mode" )
}

install_router() {
    local router_mode="${1:-static}"

    if [[ "$router_mode" != "dynamic" && "$router_mode" != "static" ]]; then
        echo "  Invalid router mode: $router_mode" >&2
        echo "  Must be 'dynamic' or 'static'" >&2
        echo "  Try: \"$0 -h\"" >&2
        exit 1
    fi

    if ! command -v incus ; then
        # Check if 'root' already has a subordinate UID mapping
        if ! grep -q "^root:" /etc/subuid; then
            echo "Creating SubUID mapping for root..."
            sudo usermod --add-subuids 1000000-1065535 root
        fi

        # Check if 'root' already has a subordinate GID mapping
        if ! grep -q "^root:" /etc/subgid; then
            echo "Creating SubGID mapping for root..."
            sudo usermod --add-subgids 1000000-1065535 root
        fi

        sudo dnf install -y incus btrfs-progs

        sudo systemctl enable --now incus.socket
        sudo systemctl enable --now incus

        # Enable container launch without sudo
        sudo usermod -aG incus-admin $USER

        echo " : initializing incus"
        sudo incus admin init --auto
        set +e
        # Add the default storage pool to the 'default' profile
        sudo incus storage create default btrfs
        sudo incus profile device add default root disk path=/ pool=default
        # Add the default network bridge to the 'default' profile
        sudo incus network create incusbr0 ipv4.address=auto ipv6.address=none
        sudo incus profile device add default eth0 nic network=incusbr0 name=eth0
        set -e

        if [ "$(firewall-cmd --state)" = "running" ] ; then
            # Relax firewall rules for DHCP assignment
            echo " : enabling incus in firewalld"
            sudo firewall-cmd --zone=trusted --change-interface=incusbr0 --permanent
            sudo firewall-cmd --reload
            sudo systemctl restart incus
        fi

        echo " : incus installed successfully!"
    fi

    export $(compgen -v)
    export -f setup_router
    sg incus-admin -c "setup_router \"$router_mode\""
}

install_bridge() {
     echo "allow all" > /tmp/bridge.conf
     if [ -f /usr/local/libexec/qemu-bridge-helper ]; then
         echo "installing /usr/local/libexec/qemu-bridge-helper"
         sudo chmod 4755 /usr/local/libexec/qemu-bridge-helper
         sudo mkdir -p /usr/local/etc/qemu
         sudo cp /tmp/bridge.conf /usr/local/etc/qemu/bridge.conf
     elif [ -f /usr/libexec/qemu-bridge-helper ]; then
         echo "installing /usr/libexec/qemu-bridge-helper"
         sudo chmod 4755 /usr/libexec/qemu-bridge-helper
         sudo cp /tmp/bridge.conf /etc/qemu/bridge.conf
     else
         echo "No qemu-bridge-helper found!"
    fi
}

install_virt() {
    if ! command -v qemu-system-x86_64 ; then
        sudo dnf install -y qemu-kvm qemu-img
    fi
    install_bridge
}

install_qemu() {
    sudo yum remove -y qemu-kvm libvirt libvirt-python libguestfs-tools virt-install virt-viewer
    sudo yum remove -y qemu*
    sudo yum remove -y "*virt"* "*virsh*"
    sudo dnf remove -y libvirt-libs
    sudo dnf install -y --skip-unavailable libaio-devel libcap-ng-devel libiscsi-devel capstone-devel \
         gtk3-devel libsdl2-devel vte291-devel ncurses-devel \
         libseccomp-devel nettle-devel libattr-devel libjpeg-devel \
         brlapi-devel libgcrypt-devel lzo-devel snappy-devel \
         librdmacm-devel libibverbs-devel cyrus-sasl-devel libpng-devel \
         libuuid-devel pulseaudio-libs-devel curl-devel libssh-devel \
         systemtap-sdt-devel libusbx-devel libslirp-devel
    sudo dnf install -y --skip-unavailable git glib2-devel libfdt-devel pixman-devel \
        zlib-devel bzip2 ninja-build python3 python3-tomli python3-jsonschema

    pushd $HOME
    if [ ! -d qemu ]; then
       git clone https://gitlab.com/qemu-project/qemu.git
       pushd qemu
       mkdir build
       pushd build
       echo "Configure qemu with: ../configure --target-list=x86_64-softmmu --enable-slirp 2>&1 | tee -a configure_1.log"
       ../configure --target-list=x86_64-softmmu --enable-slirp 2>&1 | tee -a configure_1.log
       echo "Make qemu with: make -j4 2>&1 | tee -a make_1.log"
       make -j4 2>&1 | tee -a make_1.log
       ./qemu-system-x86_64 --version
       echo "Installing qemu with:"
       echo "sudo make install 2>&1 | tee -a install.log"
       sudo make install 2>&1 | tee -a install.log
       echo ""
       echo "Test qemu with:"
       echo "$PWD/qemu-img create -f qcow2 test.qcow2 16G"
       echo "$PWD/qemu-system-x86_64 -m 1024 -enable-kvm -drive if=virtio,file=test.qcow2,cache=none -cdrom $DIR/ISO/Fedora-Server-dvd-x86_64-42-1.1.iso"
       echo ""
       echo "Deinstall quemu with:"
       echo "sudo make uninstall 2>&1 | tee -a uninstall.log"
       popd
       popd
       popd
    fi

    install_bridge
}

clean_edk2() {
    pushd $DIR
    if [ ! -d ISO ]; then
        mkdir -p ISO
    else
        rm -f  ISO/OVMF_CODE.fd
        rm -f  ISO/OVMF_VARS.fd
        rm -f  ISO/NvmeOfCli.efi
        rm -f  ISO/VConfig.efi
    fi
    popd
}

install_edk2_to_host() {
    pushd $DIR

    if [ ! -f ISO/OVMF_CODE.fd ]; then
        echo "file ISO/OVMF_CODE.fd not found!"
        exit 1
    fi

    rm -f  host-vm/OVMF_CODE.fd
    rm -f  host-vm/vm_vars.fd
    rm -f  host-vm/eficonfig/NvmeOfCli.efi
    rm -f  host-vm/eficonfig/VConfig.efi
    cp -fv ISO/OVMF_CODE.fd host-vm/OVMF_CODE.fd
    cp -fv ISO/OVMF_VARS.fd host-vm/vm_vars.fd
    cp -fv ISO/NvmeOfCli.efi host-vm/eficonfig/NvmeOfCli.efi
    cp -fv ISO/VConfig.efi host-vm/eficonfig/VConfig.efi
    popd
}

install_edk2() {
    pushd $DIR

    install_devel_pkgs

    if [ ! -d edk2 ]; then
        mkdir -p edk2
        pushd edk2
        # Timberland currently has two different release candidate branches to test.
        # Either one of these branches should work.
        #  Note: replace http for git@github.com:timberland-sig/edk2.git with
        #  git config url."ssh://git@github.com/timberland-sig".insteadOf https://github.com/timberland-sig

        git clone -b "$EDK2_REPO_BRANCH" "$EDK2_REPO_URL"
        pushd edk2
        git submodule update --init --recursive
        popd
        popd
    fi
    pushd edk2/edk2
    make -C BaseTools clean
    rm -rf Build
    rm -f build.log
    make -C BaseTools
    source edksetup.sh
    build -t GCC -a X64 -p OvmfPkg/OvmfPkgX64.dsc -D NETWORK_SNP_ENABLE=FALSE -D NETWORK_IP6_ENABLE=FALSE \
        -D NETWORK_ISCSI_ENABLE=FALSE -D NETWORK_PXE_BOOT_ENABLE=FALSE 2>&1 | tee -a build.log

    clean_edk2

    rm -f  $DIR/ISO/$OVMF_ZIP

    cp -fv Build/OvmfX64/DEBUG_GCC/FV/OVMF_CODE.fd $DIR/ISO/OVMF_CODE.fd
    cp -fv Build/OvmfX64/DEBUG_GCC/FV/OVMF_VARS.fd $DIR/ISO/OVMF_VARS.fd
    cp -fv Build/OvmfX64/DEBUG_GCC/X64/VConfig.efi $DIR/ISO/VConfig.efi
    cp -fv Build/OvmfX64/DEBUG_GCC/X64/NvmeOfCli.efi $DIR/ISO/NvmeOfCli.efi

    install_edk2_to_host

    popd
}

install_edk2_zip() {
    pushd $DIR

    clean_edk2

    if [ ! -f ISO/$OVMF_ZIP ]; then
        pushd ISO
        wget --no-check-certificate  $OVMF_URL/$OVMF_ZIP
        popd
    fi

    if [ ! -f ISO/OVMF_CODE.fd ]; then
        pushd ISO
        unzip $OVMF_ZIP
        popd
    fi

    install_edk2_to_host

    popd
}

while getopts "h" opt; do
        case "${opt}" in
                h)
                        display_help >&2
                        exit 0
                ;;
                *)
                        echo "  Invalid argument: -$OPTARG" >&2
                        echo "  Try: \"$0 -h\"" >&2
                        exit 1
                ;;
        esac
done

shift "$((OPTIND-1))"   # Discard the options and sentinel --
MODE=$(echo "$@" | tr -t '/' ' ' | awk '{print $1}')

if [ -z "${MODE}" ]; then
     echo "Try: \"$0 -h\"" >&2
fi

shift 1
NEWARGS="$@"

case "${MODE}" in
    quick*|install)
        install_user
        install_virt
        install_edk2_zip
        install_network
    ;;
    test)
        pushd target-vm
        make auto-start QEMU_ARGS="-vnc :0"
        popd
        pushd host-vm
        make setup QEMU_ARGS="-vnc :1"
        popd
    ;;
    user)
        install_user
    ;;
    devel)
        install_devel
    ;;
    devel_ssh)
        install_devel_ssh
    ;;
    env)
        install_env
    ;;
    virt)
        install_virt
    ;;
    qemu)
        install_qemu
    ;;
    net)
        install_network $NEWARGS
    ;;
    router)
        install_router $NEWARGS
    ;;
    edk2)
	install_edk2
    ;;
    edk2_zip)
	install_edk2_zip
    ;;
    *)
    echo "  Invalid argument: $MODE" >&2
    echo "  Try: \"$0 -h\"" >&2
    exit 1
    ;;
esac
