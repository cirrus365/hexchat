#!/usr/bin/env python3
"""Create and validate a relocatable Apple Silicon HexChat.app."""

import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tempfile


SYSTEM_PATHS = ("/usr/lib/", "/System/Library/")


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def output(*args):
    return subprocess.check_output(args, text=True)


def dependencies(binary):
    result = output("otool", "-L", str(binary))
    return [line.strip().split(" (compatibility", 1)[0]
            for line in result.splitlines()[1:] if line.strip()]


def rpaths(binary):
    result = output("otool", "-l", str(binary))
    return re.findall(r"cmd LC_RPATH\n\s+cmdsize \d+\n\s+path (.*?) \(offset",
                      result)


def minimum_macos(binary):
    result = output("xcrun", "vtool", "-show-build", str(binary))
    match = re.search(r"^\s+minos\s+([0-9.]+)", result, re.MULTILINE)
    if not match:
        raise RuntimeError(f"Cannot determine macOS target for {binary}")
    return match.group(1)


def version_tuple(version):
    return tuple(int(part) for part in version.split("."))


def is_macho(path):
    return path.is_file() and subprocess.run(
        ["otool", "-L", str(path)], stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL).returncode == 0


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    destination.chmod(destination.stat().st_mode | 0o200)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("--output", type=Path, default=Path("osx/HexChat.app"))
    parser.add_argument("--sign", metavar="IDENTITY",
                        help="Code-signing identity; '-' creates an ad-hoc signature")
    parser.add_argument("--minimum-macos", default="14.0")
    parser.add_argument("--allow-newer-dependencies", action="store_true",
                        help="Allow dependencies newer than --minimum-macos (local testing only)")
    args = parser.parse_args()

    build_dir = args.build_dir.resolve()
    output_app = args.output.resolve()
    if not (build_dir / "meson-info/intro-buildoptions.json").is_file():
        parser.error(f"{build_dir} is not a configured Meson build directory")
    if output_app.suffix != ".app":
        parser.error("--output must have an .app extension")

    options = json.loads((build_dir / "meson-info/intro-buildoptions.json").read_text())
    prefix = Path(next(item["value"] for item in options if item["name"] == "prefix"))
    project = json.loads((build_dir / "meson-info/intro-projectinfo.json").read_text())
    contents = output_app / "Contents"
    resources = contents / "Resources"
    lib_dir = resources / "lib"

    with tempfile.TemporaryDirectory(prefix="hexchat-install-", dir=build_dir) as staging:
        stage = Path(staging)
        env = os.environ.copy()
        env["DESTDIR"] = str(stage)
        run("meson", "install", "-C", str(build_dir), "--no-rebuild", env=env,
            stdout=subprocess.DEVNULL)
        installed_prefix = stage / str(prefix).lstrip("/")
        executable = installed_prefix / "bin/hexchat"
        if not executable.is_file():
            raise RuntimeError(f"Installed executable not found: {executable}")

        if output_app.exists():
            shutil.rmtree(output_app)
        (contents / "MacOS").mkdir(parents=True)
        copy(executable, contents / "MacOS/hexchat-bin")
        copy(Path(__file__).with_name("launcher.sh"), contents / "MacOS/HexChat")
        (contents / "MacOS/HexChat").chmod(0o755)
        copy(Path(__file__).with_name("hexchat.icns"), resources / "hexchat.icns")
        (resources / "etc/gtk-2.0").mkdir(parents=True)
        copy(Path(__file__).with_name("gtkrc"), resources / "etc/gtk-2.0/gtkrc")

        with Path(__file__).with_name("Info.plist.in").open("rb") as source:
            info = plistlib.loads(source.read().replace(
                b"@VERSION@", project["version"].encode()))
        info["LSMinimumSystemVersion"] = args.minimum_macos
        (contents / "Info.plist").write_bytes(plistlib.dumps(info))

        for directory in ("share/locale", "share/icons"):
            source = installed_prefix / directory
            if source.is_dir():
                shutil.copytree(source, resources / directory)

        plugin_source = installed_prefix / "lib/hexchat/plugins"
        if plugin_source.is_dir():
            shutil.copytree(plugin_source, lib_dir / "hexchat/plugins")

        query_loaders = shutil.which("gdk-pixbuf-query-loaders")
        if not query_loaders:
            raise RuntimeError("gdk-pixbuf-query-loaders is required")
        copy(query_loaders, resources / "bin/gdk-pixbuf-query-loaders")
        query_immodules = shutil.which("gtk-query-immodules-2.0")
        if not query_immodules:
            raise RuntimeError("gtk-query-immodules-2.0 is required")
        copy(query_immodules, resources / "bin/gtk-query-immodules-2.0")

        gtk_prefix = Path(output("pkg-config", "--variable=prefix", "gtk+-2.0").strip())
        gtk_version = output("pkg-config", "--variable=gtk_binary_version",
                             "gtk+-2.0").strip()
        immodule_source = gtk_prefix / "lib/gtk-2.0" / gtk_version / "immodules"
        immodule_dir = lib_dir / "gtk-2.0" / gtk_version / "immodules"
        for module in immodule_source.glob("*.so"):
            copy(module, immodule_dir / module.name)
        module_dir = Path(output("pkg-config", "--variable=gdk_pixbuf_moduledir",
                                 "gdk-pixbuf-2.0").strip())
        module_version = output("pkg-config", "--variable=gdk_pixbuf_binary_version",
                                "gdk-pixbuf-2.0").strip()
        loader_dir = lib_dir / "gdk-pixbuf-2.0" / module_version / "loaders"
        for loader in module_dir.glob("*.so"):
            copy(loader, loader_dir / loader.name)

        fontconfig_prefix = Path(output("pkg-config", "--variable=prefix",
                                       "fontconfig").strip())
        fontconfig_conf = fontconfig_prefix / "etc/fonts/fonts.conf"
        if fontconfig_conf.is_file():
            shutil.copytree(fontconfig_conf.parent, resources / "etc/fonts")

        certificate = Path(output("pkg-config", "--variable=ca_bundle_path",
                                  "ca-certificates").strip()) if subprocess.run(
            ["pkg-config", "--exists", "ca-certificates"]).returncode == 0 else None
        if not certificate or not certificate.is_file():
            candidates = [prefix / "etc/ca-certificates/cert.pem",
                          Path("/opt/homebrew/etc/ca-certificates/cert.pem"),
                          Path("/etc/ssl/cert.pem")]
            certificate = next((path for path in candidates if path.is_file()), None)
        if certificate is None:
            raise RuntimeError("A PEM CA certificate bundle is required")
        copy(certificate, resources / "share/certs/cacert.pem")

        # Copy every non-system dynamic library and retain its origin for the
        # dependency inventory. Libraries with duplicate names are rejected.
        origins = {}
        aliases = {}
        binaries = [contents / "MacOS/hexchat-bin",
                    resources / "bin/gdk-pixbuf-query-loaders",
                    resources / "bin/gtk-query-immodules-2.0"]
        binaries += [path for path in resources.rglob("*")
                     if path.suffix in (".so", ".dylib") and is_macho(path)]
        index = 0
        while index < len(binaries):
            binary = binaries[index]
            index += 1
            for dependency in dependencies(binary):
                if dependency.startswith(SYSTEM_PATHS):
                    continue
                source = Path(dependency)
                if dependency.startswith("@rpath/"):
                    source_name = dependency.removeprefix("@rpath/")
                    original = origins.get(binary.name, binary)
                    candidates = []
                    for rpath in rpaths(binary):
                        if rpath.startswith("@loader_path"):
                            rpath = rpath.replace("@loader_path", str(original.parent), 1)
                        if not rpath.startswith("@"):
                            candidates.append(Path(rpath) / source_name)
                    source = next((path for path in candidates if path.is_file()),
                                  Path(dependency))
                if not source.is_absolute() or not source.is_file():
                    raise RuntimeError(f"Unresolvable dependency {dependency} in {binary}")
                source = source.resolve()
                name = source.name
                aliases[dependency] = name
                if name in origins and origins[name] != source:
                    raise RuntimeError(f"Conflicting libraries named {name}")
                if name not in origins:
                    destination = lib_dir / name
                    copy(source, destination)
                    origins[name] = source
                    binaries.append(destination)

        inventory = []
        newer = []
        minimum = version_tuple(args.minimum_macos)
        for binary in binaries:
            archs = output("lipo", "-archs", str(binary)).split()
            if "arm64" not in archs:
                raise RuntimeError(f"Not an ARM64 binary: {binary}")
            target = minimum_macos(binary)
            if version_tuple(target) > minimum:
                newer.append(f"{binary.relative_to(output_app)} targets macOS {target}")
            if binary.parent == lib_dir:
                inventory.append({"name": binary.name,
                                  "source": str(origins[binary.name]),
                                  "minimum_macos": target})
            args_install = ["install_name_tool"]
            if binary.parent == lib_dir:
                args_install += ["-id", f"@rpath/{binary.name}"]
            for dependency in dependencies(binary):
                name = aliases.get(dependency, Path(dependency).name)
                if name in origins:
                    args_install += ["-change", dependency, f"@rpath/{name}"]
            for rpath in rpaths(binary):
                if not rpath.startswith("@"):
                    args_install += ["-delete_rpath", rpath]
            if binary.parent == contents / "MacOS":
                rpath = "@executable_path/../Resources/lib"
            elif binary.parent == lib_dir:
                rpath = "@loader_path"
            else:
                rpath = "@loader_path/" + os.path.relpath(lib_dir, binary.parent)
            args_install += ["-add_rpath", rpath]
            run(*args_install, str(binary), stdout=subprocess.DEVNULL)

        if newer and not args.allow_newer_dependencies:
            raise RuntimeError("Dependencies exceed the requested macOS minimum:\n" +
                               "\n".join(newer))

        unresolved = []
        for binary in binaries:
            for dependency in dependencies(binary):
                if dependency.startswith(SYSTEM_PATHS) or dependency.startswith("@rpath/"):
                    continue
                if dependency.startswith("/") or dependency.startswith("@"):
                    unresolved.append(f"{binary}: {dependency}")
        if unresolved:
            raise RuntimeError("Unresolved bundle dependencies:\n" + "\n".join(unresolved))

        (resources / "dependency-inventory.json").write_text(
            json.dumps(sorted(inventory, key=lambda item: item["name"]), indent=2) + "\n")
        with (contents / "Info.plist").open("rb") as info_file:
            plistlib.load(info_file)

        if args.sign:
            for binary in sorted(binaries, key=lambda path: len(path.parts), reverse=True):
                run("codesign", "--force", "--timestamp=none", "--sign", args.sign,
                    str(binary), stdout=subprocess.DEVNULL)
            run("codesign", "--force", "--timestamp=none", "--sign", args.sign,
                str(output_app), stdout=subprocess.DEVNULL)
            run("codesign", "--verify", "--strict", str(output_app), stdout=subprocess.DEVNULL)

        print(f"Created {output_app} ({len(inventory)} bundled libraries)")
        if newer:
            print("WARNING: local build only; " + "; ".join(newer))


if __name__ == "__main__":
    main()
