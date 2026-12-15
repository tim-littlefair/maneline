#! /bin/sh

# Copyright Tim Littlefair 2026

# All original parts of the Maneline project are licensed
# under the GNU Public License, version 2, see:
# https://github.com/tim-littlefair/maneline/blob/main/LICENSE
# for full details of the license

# This script is designed to run on a 64-bit RPi device 
# running Raspberry Pi OS 'Trixie' or later or a similar
# operating system under 'sudo' credentials.  Before 
# running this script, the OS needs to have been configured
# with an initial user capable of running the script 
# as root (either using 'sudo' or via a login on the root 
# account), and needs to have access to the global Internet
# (either via configuration of a WiFi SSID/password or 
# through a hard-wired ethernet connection).

# The purpose of the script is to provide a 'one-stop-shop'
# installation of the maneline program as an automatically 
# started system service.

# The main functions the script are as follows:
# Phase 1: create a user 'maneline' to own the the maneline 
#          CLI/Web apps and associated stuff
# Phase 2: check the current version of bluez installed, 
#          and if the version is earlier than 5.88 
#          uninstall the OS distributed version of bluez,
#          mark all packages derived from bluez as to 
#          as to be held back from the Debian installation 
#          infrastructure and build and install bluez 5.88
#          from source released at:
#          https://github.com/bluez/bluez/releases/tag/5.88
# Phase 3-X: TBD

# As far as possible, this script is intended to be idempotent.


# Phase 1: Create user and group 'maneline'

# In order to achieve idempotency any prior user and group
# created by this script will be deleted
deluser_output=$(deluser maneline --remove-all-files 2>&1)
echo "$deluser_output" | grep --silent "does not exist"
if [ "$?" = "0" ]
then
    echo "No previous user 'maneline'"
else
    # If a user was created successfully, a group with the 
    # same name will have been created as a side effect
    delgroup maneline
    echo "Previous user and group 'maneline' have been deleted"
fi

adduser maneline --disabled-password --gecos "Maneline Project,111,12345,54321,by tim-littlefair@github"

# end of phase 1

# Phase 2: bluez version check and build from source if required
# For now, 5.88 is the latest version released so we require an 
# exact match and don't need to tolerate higher versions
btctl_version_output=$(bluetoothctl --version)
if [ "$btctl_version_output" = "bluetoothctl: 5.88" ]
then
    echo "Bluez 5.88 already installed - no need to build from source"
else
    # Uninstalling bluez and all of its derivative packages breaks network-manager
    # so we just mark all of them to hold in their current state, apt should leave them alone
    # and our build-from-source will overwrite the original versions.
    bluez_packages=$(apt search bluez 2>&1 | grep 5.82 | grep -E "^[^/]*" -o )
    apt-mark hold $bluez_packages 

    rm -rf /usr/local/src/bluez-*
    wget -O - https://github.com/bluez/bluez/archive/refs/tags/5.88.tar.gz | tar xzvf - -C /usr/local/src 

    # Build from source recipe from:
    # https://saveriomiroddi.github.io/Upgrading-the-Bluetooth-Bluez-stack-on-Ubuntu/
    apt install -y libical-dev python3-docutils \
        autoconf libtool-bin libglib2.0-dev libdbus-1-dev libudev-dev udev \
        libreadline-dev 

    cd /usr/local/src/bluez-5.88
    ./bootstrap
    ./configure --disable-systemd --with-udevdir=/lib/udev \
        --prefix=/usr --mandir=/usr/share/man --sysconfdir=/etc --localstatedir=/var \
        --libexecdir=/usr/lib
    make -j 3
    make install
fi

