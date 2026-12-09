#!/bin/sh
set -eu

macos_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
contents_dir=$(dirname "$macos_dir")
resources_dir="$contents_dir/Resources"
lib_dir="$resources_dir/lib"
cache_dir="${XDG_CACHE_HOME:-$HOME/Library/Caches}/org.hexchat"

mkdir -p "$cache_dir"
export HEXCHAT_LIBDIR="$lib_dir/hexchat/plugins"
export HEXCHAT_LOCALEDIR="$resources_dir/share/locale"
export HEXCHAT_CERT_FILE="$resources_dir/share/certs/cacert.pem"
export GTK2_RC_FILES="$resources_dir/etc/gtk-2.0/gtkrc"
export XDG_DATA_DIRS="$resources_dir/share${XDG_DATA_DIRS:+:$XDG_DATA_DIRS}"
export FONTCONFIG_PATH="$resources_dir/etc/fonts"
export SSL_CERT_FILE="$HEXCHAT_CERT_FILE"
unset OPENSSL_CONF

# The cache must contain the app's current path, so create it outside the
# signed bundle. This also works when the app is moved or renamed.
for loader_dir in "$lib_dir"/gdk-pixbuf-2.0/*/loaders; do
    break
done
if [ ! -d "$loader_dir" ]; then
    echo "HexChat: bundled image loaders are missing" >&2
    exit 1
fi
loader_cache="$cache_dir/gdk-pixbuf.loaders"
tmp_cache=$(mktemp "$cache_dir/gdk-pixbuf.XXXXXX")
if GDK_PIXBUF_MODULEDIR="$loader_dir" DYLD_LIBRARY_PATH="$lib_dir" \
    "$resources_dir/bin/gdk-pixbuf-query-loaders" > "$tmp_cache"; then
    mv "$tmp_cache" "$loader_cache"
else
    rm -f "$tmp_cache"
    echo "HexChat: unable to initialize image loaders" >&2
    exit 1
fi
export GDK_PIXBUF_MODULE_FILE="$loader_cache"

for immodule_dir in "$lib_dir"/gtk-2.0/*/immodules; do
    break
done
immodule_cache="$cache_dir/gtk.immodules"
tmp_cache=$(mktemp "$cache_dir/gtk-immodules.XXXXXX")
if DYLD_LIBRARY_PATH="$lib_dir" "$resources_dir/bin/gtk-query-immodules-2.0" \
    "$immodule_dir"/*.so > "$tmp_cache"; then
    mv "$tmp_cache" "$immodule_cache"
else
    rm -f "$tmp_cache"
    echo "HexChat: unable to initialize input methods" >&2
    exit 1
fi
export GTK_IM_MODULE_FILE="$immodule_cache"

exec "$macos_dir/hexchat-bin" "$@"
