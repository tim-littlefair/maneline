#!/bin/sh

set -e

if [ ! "$0" = "scripts/rebuild_sdk.sh" ]
then
    echo "This script should be run from the base directory of the repository."
    echo "The invocation line must start with 'scripts/rebuild_sdk.sh'"
    exit 1
fi

start_dir=$(pwd)

# The purpose of this script is to build a composite SDK for
# Maneline development, which consists of the following components:
# + a vendor Java Development Kit
# + a vendor Android SDK
# + the user preferences directory where the Android SDK
#   stores its settings
# + a gradle user home directory where gradle packages
#   are cached after first use.
# An installation of the Balena command line interface (CLI)
# An installation of Lua

# The Android and Balena tools release changes from month to month,
# I attempt to pick up these tool releases within about a month.

# The latest versions of the Java and Lua language dependencies
# change more slowly, but when changes occur they are likely to
# be more impactful.
#
# For Java, while the project remains under active development,
# I intend to ensure that the versions selected are within the
# upstream support window, but upgrades will be undertaken
# less often (i.e. to retire a major version before its support
# window ends).

# For Lua, version 5.1 has long outlived its upstream support
# life, but the community using the language has split, with
# projects using the LuaJIT implementation of the language
# (which conforms to 5.1 documentation) allegedly outnumbering
# projects using supported versions of the original implementation.
# For the moment, I am using the original implementation at
# version 5.1, but will consider switching to a later version
# (or perhaps to LuaJIT) at a later date.

# For both Lua and Java, this script will download and install
# latest available versions alongside the older versions presently
# in use, to make it easy to investigate the impact of an upgrade
# at any point in time when it is convenient to do so.

# The maneline SDK could be anywhere but it is recommended
# it should sit as a sibling directory alongside the
# root of the Git repository so that
# a) there is no danger of accidentally checking the 
# SDK in; and
# b) SDK tools can be run manually from a shell in the
# root of the repository using command lines based on
# easy to remember relative paths.
# This script enforces that recommendation by accepting
# the path relative to the parent of the Git repo as
# its parameter.

if [ ! -z "$1" ]
then
    SDK_NAME=$1
    echo SDK name from command line argument: $SDK_NAME
elif [ ! -z "$SDK_NAME" ]
then
    echo SDK name from environment: $SDK_NAME
    # Environment variable is intended for use in a CI
    # job where a new SDK is built from scratch
    # before building the FHAU project itself
else
    echo No value found for SDK name
    exit 1
fi

sdk_reldir=../$SDK_NAME

# The script expects that when it runs, the 
# development environment directory will not exist...
if [ -e $sdk_reldir ]
then
  echo There is either a file or a directory at $sdk_reldir.
  echo Please check the content of this location and remove
  echo it manually before running this script again.
  exit 2
fi

# ... but its parent will
mkdir $sdk_reldir
if [ ! "$?" = "0" ]
then
  echo Unable to create devenv at $sdk_reldir
  exit 3
fi
cd $sdk_reldir
sdk_absdir=$(pwd)
echo Absolute path to SDK is $sdk_absdir

# ... and a download cache might or might not
cache_reldir=../cache
if [ ! -d $cache_reldir ]
then
  mkdir $cache_reldir
  if [ ! "$?" = "0" ]
  then
    echo Unable to create cache
    exit 4
  fi
fi
cd $cache_reldir
cache_absdir=$(pwd)
cd $sdk_absdir

# Linux/x64 is the primary build platform

# This script may also be able to create a viable
# command line build environment on macOS but testing  
# on this platform will be infrequent and will be 
# limited to hardware available to the Maneline
# developer(s), which presently consists of:
# one MBP-mid2012 running macOS 10.15 Catalina and 
# one MBP-late2011 running whatever macOS version is 
# currently supported by OpenCore Legacy Patcher
# (macOS 15.5 as at August 2025)

# It may be possible to create a viable command line
# build environment on Windows (either in the native 
# command line or in WSL), but this script does not
# and will not attempt to do this.

# Development presently standardises on JDK 25, using
# Oracle's openjdk archive at
# https://jdk.java.net/archive/
# under the GPLv2+classpath exception license conditions.

# It also uses Android command line tools,
# URLs for these are available at
# https://developer.android.com/studio#command-line-tools-only

download_and_unpack () {
  _url=$1
  _unpack_cmd=$2

  _file_bn=$(basename $(echo $_url | sed -e s^https:/^^))
  if [ ! -e $cache_absdir/$_file_bn ]
  then
    echo Downloading $_url
    curl -L $_url -o $cache_absdir/$_file_bn
  fi
  echo Unpacking $cache_absdir/$_file_bn
  $_unpack_cmd $cache_absdir/$_file_bn
}

build_bluez() {
  _dir=$1
  echo Building $_dir
  cd $sdk_absdir/$_dir
  bluez_install_base=`pwd`
  ./bootstrap
  ./configure --prefix=$bluez_install_base \
              --sysconfdir=$bluez_install_base/etc \
              --localstatedir=$bluez_install_base/var \
              --enable-library \
              --disable-systemd \
              --with-udevdir=/usr/lib/udev
  make
  make check
  cd ..
  echo $_dir built
}

set_java_home () {
  _jdkver=$1

  if [ -d $sdk_absdir/$_jdkver ]
  then
    # Linux location
    export JAVA_HOME=$sdk_absdir/$_jdkver
  elif [ -d $sdk_absdir/$_jdkver.jdk/Contents/Home ]
  then
    # macOS location
    export JAVA_HOME=$sdk_absdir/$_jdkver.jdk/Contents/Home
  else
    echo Could not find appropriate JAVA_HOME
    exit 5
  fi
}

build_lua () {
  _dir=$1
  _lua_make_target=$2

  echo Building $_dir
  cd $_dir
  make $_lua_make_target
  if [ ! -d bin ]
  then
    mkdir bin
    mv src/lua src/luac bin    
  fi
  cd ..
  echo $_dir built
}

build_luarocks () {
  _dir=$1
  _luadir=$sdk_absdir/$2

  echo Building $_dir for $luadir
  cd $_dir
  ./configure --prefix=$_luadir \
    --with-lua=$_luadir \
    --with-lua-bin=$_luadir/bin \
    --with-lua-include=$_luadir/src \
    --with-lua-lib=$_luadir/src
  make
  make install
  make clean
  for p in \
    luasec luasocket lualogging luafilesystem lua-cjson cqueues \
    mimetypes lzlib pegasus
  do
    $_luadir/bin/luarocks install $p $luarocks_dir_args
  done
  cd ..
  echo $_dir for $luadir built
}

build_pyvenv_for_moonshine_wrangler() {
  # maneline does not presently use Python directly but sister project
  # moonshine-wrangler (reverse engineering, documentation and code
  # generation, including generating source files for maneline) does
  # => create a virtual environment pre-populated with the required
  # packages.
  python3.14 -m venv python.venv
  PYTHON_VENV=$sdk_absdir/python.venv
  $PYTHON_VENV/bin/pip install flake8 pycodestyle pytest requests sphinx 
  # Experimental scripts in the directory ble-python-scripts require
  # a BLE python library called bleak on macOS, and a DBUS library called 
  # dbus_fast on Linux.
  $PYTHON_VENV/bin/pip install bleak dbus_fast
}

## Latest versions of the key packages

# from https://github.com/bluez/bluez/releases
bluez_version=5.88

# from https://docs.balena.io/reference/balena-cli/latest/
balena_version=v25.2.35

android_cltools_version=15859902

osname=$(uname -s)
if [ "$osname" = "Linux" ]
then
  #TODO: avoid sudo here 
  sudo apt install lib32z1-dev libreadline-dev libssl-dev autoconf libtool libdbus-1-3 libdbus-1-dev libudev-dev libical-dev python3-docutils zint
  bluez_url=https://github.com/bluez/bluez/archive/refs/tags/5.88.zip
  jdk25_url=https://download.oracle.com/java/25/latest/jdk-25_linux-x64_bin.tar.gz
  balena_cli_url=https://github.com/balena-io/balena-cli/releases/download/${balena_version}/balena-cli-${balena_version}-linux-x64-standalone.tar.gz
  android_cltools_url=https://dl.google.com/android/repository/commandlinetools-linux-${android_cltools_version}_latest.zip
  lua_make_target=linux
elif [ "$osname" = "Darwin" ]
then
  # For now, Intel binaries are preferred to those for Apple Silicon
  jdk25_url=https://download.oracle.com/java/25/latest/jdk-25_macos-x64_bin.tar.gz
  balena_cli_url=https://github.com/balena-io/balena-cli/releases/download/${balena_version}/balena-cli-${balena_version}-macOS-x64-standalone.tar.gz
  android_cltools_url=https://dl.google.com/android/repository/commandlinetools-mac_x86_64-${android_cltools_version}_latest.zip
  lua_make_target=macosx
  # luasec and cqueues require additional arguments to find the openssl/openssl3
  # installations provided by macports.org
  luarocks_dir_args="OPENSSL_DIR=/opt/local CRYPTO_DIR=/opt/local"
fi

# Lua is downloaded as source - same on both architectures
# (but in either case C/C++/autoconf build tools will be required)
lua54_url=https://www.lua.org/ftp/lua-5.4.9.tar.gz
luarocks_url=https://luarocks.org/releases/luarocks-3.13.0.tar.gz

download_and_unpack $bluez_url "unzip"
build_bluez bluez-$bluez_version

download_and_unpack $jdk25_url "tar xzvf"
set_java_home jdk-25.0.5.0.3

download_and_unpack $lua54_url "tar xzvf"
download_and_unpack $luarocks_url "tar xzvf"
build_lua lua-5.4.9 $lua_make_target
build_lua lua-5.4.9 all
build_luarocks luarocks-3.13.0 lua-5.4.9

export LUA_HOME=$sdk_absdir/lua-5.4.9
export LUA_PATH="$LUA_HOME/share/lua/5.4/?.lua;$LUA_HOME/share/lua/5.4/?/init.lua;;"
export LUA_CPATH="$LUA_HOME/lib/lua/5.4/?.so;;"

download_and_unpack $balena_cli_url "tar xzvf"
mv balena balena-$balena_version
BALENA_HOME=$sdk_absdir/balena-$balena_version

mkdir -p Android/cmdline-tools
download_and_unpack $android_cltools_url "unzip -d Android/cmdline-tools"
mv Android/cmdline-tools/cmdline-tools Android/cmdline-tools/latest
ANDROID_USER_HOME=$(pwd)/Android

build_pyvenv_for_moonshine_wrangler

cat > $sdk_absdir/sdk-vars.sh <<+

JAVA_HOME=$JAVA_HOME
ANDROID_USER_HOME=$ANDROID_USER_HOME
ANDROID_HOME=$ANDROID_USER_HOME
GRADLE_USER_HOME=$sdk_absdir/gradle-user-home
GRADLE_LOCAL_JAVA_HOME=$JAVA_HOME
BALENA_HOME=$BALENA_HOME
LUA_HOME=$LUA_HOME
PYTHON_VENV=$PYTHON_VENV

export JAVA_HOME LUA_HOME BALENA_HOME
export ANDROID_HOME ANDROID_USER_HOME GRADLE_USER_HOME GRADLE_LOCAL_JAVA_HOME

# Note that the custom entries are added to PATH in reverse order of priority
PATH=\$BALENA_HOME/bin:\$PATH
PATH=\$ANDROID_HOME/cmdline-tools/latest/bin:\$PATH
PATH=\$LUA_HOME/bin:\$PATH
PATH=\$JAVA_HOME/bin:\$PATH
export PATH

LUA_PATH="$LUA_PATH"
LUA_CPATH="$LUA_CPATH"
export LUA_PATH LUA_CPATH

if [ ! -z "$PYTHON_VENV" ]
then
  . $PYTHON_VENV/bin/activate
fi

+

. $sdk_absdir/sdk-vars.sh

# We need to overwrite a non-version-controlled file in the root
# directory of the repository to ensure the SDK is found by Gradle
cat > $start_dir/local.properties <<+
# local.properties file overwritten by $0 on $(date --iso-8601)
sdk.dir=$sdk_absdir/Android
+

android_sdk_installer="$ANDROID_HOME/cmdline-tools/latest/bin/android sdk"

# I haven't yet found a way of caching the Android SDK download packages

# Note that build-tools;35.0.0 and build_tools;36.0.0 are both still
# required, despite later versions of both being available.
# If either is missing the initial project build with gradle fails.
yes | $android_sdk_installer install --no-metrics \
  "build-tools;36.0.0" \
  "build-tools;35.0.0" \
  "platform-tools" \
  "emulator" \
  "sources;android-36" \
  "platforms;android-36" \
  "system-images;android-35;aosp_atd;x86_64"

yes | $android_sdk_installer update
#yes | $android_sdk_installer licenses > licenses.txt
$android_sdk_installer list

cd $start_dir
if [ -x ./gradlew ]
then
  time ./gradlew clean build
fi

which java
which balena
which lua
which luarocks
which android_sdk_installer
which python

exit 0

