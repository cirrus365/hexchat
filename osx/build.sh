#!/bin/sh
set -eu

cd "$(dirname "$0")/.."

build_dir=${BUILD_DIR:-build-macos}
minimum_macos=${MINIMUM_MACOS:-14.0}
brew_prefix=$(brew --prefix)

export MACOSX_DEPLOYMENT_TARGET=${MACOSX_DEPLOYMENT_TARGET:-$minimum_macos}
export PKG_CONFIG_PATH="$brew_prefix/opt/openssl@3/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"

if [ -f "$build_dir/meson-private/coredata.dat" ]; then
    meson setup --wipe "$build_dir" --prefix "$brew_prefix" --buildtype=release \
        -Dwith-lua=false -Dwith-python=false -Dwith-perl=false \
        -Dwith-fishlim=false -Dwith-checksum=false -Dwith-sysinfo=false \
        -Ddbus=disabled -Dlibcanberra=disabled -Dinstall-appdata=false "$@"
else
    meson setup "$build_dir" --prefix "$brew_prefix" --buildtype=release \
        -Dwith-lua=false -Dwith-python=false -Dwith-perl=false \
        -Dwith-fishlim=false -Dwith-checksum=false -Dwith-sysinfo=false \
        -Ddbus=disabled -Dlibcanberra=disabled -Dinstall-appdata=false "$@"
fi

meson compile -C "$build_dir"
meson test -C "$build_dir" --print-errorlogs
python3 osx/build_app.py "$build_dir" --minimum-macos "$minimum_macos" --sign -
