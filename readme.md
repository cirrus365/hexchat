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
