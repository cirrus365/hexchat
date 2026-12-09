# HexChat

HexChat is an IRC client for Windows and UNIX-like operating systems.  
See [IRCHelp.org](http://irchelp.org) for information about IRC in general.  
For more information on HexChat please read our [documentation](https://hexchat.readthedocs.org/en/latest/index.html):
- [Downloads](http://hexchat.github.io/downloads.html)
- [FAQ](https://hexchat.readthedocs.org/en/latest/faq.html)
- [Changelog](https://hexchat.readthedocs.org/en/latest/changelog.html)
- [Python API](https://hexchat.readthedocs.org/en/latest/script_python.html)
- [Perl API](https://hexchat.readthedocs.org/en/latest/script_perl.html)

## Apple Silicon

The `osx/build.sh` script builds a relocatable ARM64 `HexChat.app` using GTK's
Quartz backend. Install the dependencies with Homebrew, then run:

```sh
brew install meson pkgconf gtk+ openssl@3
./osx/build.sh
```

The default minimum is macOS 14; packaging rejects dependencies built for a
newer macOS version. On macOS 15, the current Homebrew dependency stack can be
built for local testing with `MINIMUM_MACOS=15.0 ./osx/build.sh`. The resulting
app is at `osx/HexChat.app` and is ad-hoc signed, not notarized. It includes the
CA certificate store and a `Contents/Resources/dependency-inventory.json` file
for tracking bundled-library versions. Lua, Python, Perl, and the optional
plugins are disabled in this initial build.

### Creating a DMG

After building the app, run the following commands from the repository root.
They stage the app with an **Applications** shortcut, create a compressed DMG in
`build-macos`, and verify its checksum. The version and minimum macOS version in
the filename are read from the app's `Info.plist`:

```sh
version=$(plutil -extract CFBundleShortVersionString raw osx/HexChat.app/Contents/Info.plist)
minimum_macos=$(plutil -extract LSMinimumSystemVersion raw osx/HexChat.app/Contents/Info.plist)
dmg="build-macos/HexChat-${version}-macOS${minimum_macos}-arm64.dmg"

staging=$(mktemp -d "${TMPDIR:-/tmp}/hexchat-dmg.XXXXXX")
ditto osx/HexChat.app "$staging/HexChat.app"
ln -s /Applications "$staging/Applications"
codesign --verify --deep --strict "$staging/HexChat.app"

mkdir -p build-macos
hdiutil create -volname "HexChat" -srcfolder "$staging" \
    -format UDZO -imagekey zlib-level=9 -ov "$dmg"
hdiutil verify "$dmg"
```

Open the resulting image with `open "$dmg"`. The DMG is only as portable as the
app it contains: a build made with `MINIMUM_MACOS=15.0` requires macOS 15 or
later. Ad-hoc signing is suitable for local testing; public releases should use
a Developer ID signature and Apple notarization.

HexChat still uses GTK 2, which is unsupported upstream. A current dependency
inventory and successful tests do not guarantee that the app is free of
vulnerabilities; migrating to a maintained GTK version remains necessary.

---

<sub>
X-Chat ("xchat") Copyright (c) 1998-2010 By Peter Zelezny.  
HexChat ("hexchat") Copyright (c) 2009-2014 By Berke Viktor.
</sub>

<sub>
This program is released under the GPL v2 with the additional exemption
that compiling, linking, and/or using OpenSSL is allowed. You may
provide binary packages linked to the OpenSSL libraries, provided that
all other requirements of the GPL are met.
See file COPYING for details.
</sub>
