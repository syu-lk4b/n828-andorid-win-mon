#!/usr/bin/env python3
"""Build a small API-17 APK with official Android tools, without Gradle."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
CACHE = Path.home() / "Library/Caches/homeauto/android-sdk"
BUILD = ROOT / "build"


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def artifact(name, directory, sha1=None):
    archive = CACHE / name
    destination = CACHE / directory
    if not archive.exists():
        temporary = archive.with_suffix(".download")
        print("Downloading", name, flush=True)
        with urllib.request.urlopen("https://dl.google.com/android/repository/" + name, timeout=90) as source, temporary.open("wb") as target:
            shutil.copyfileobj(source, target)
        temporary.replace(archive)
    if sha1 and hashlib.sha1(archive.read_bytes()).hexdigest() != sha1:
        raise RuntimeError("Archive checksum failed: " + name)
    if not destination.exists():
        with zipfile.ZipFile(archive) as source:
            source.extractall(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    platform = artifact("android-17_r03.zip", "platform-17")
    tools = artifact("build-tools_r35_macosx.zip", "build-tools-35", "93ab8ce91230e067b5add4bfa79919c52b27f072")
    android = next(platform.rglob("android.jar"))
    aapt = next(tools.rglob("aapt2"))
    bindir = aapt.parent
    for filename in ("aapt2", "zipalign"):
        (bindir / filename).chmod(0o755)
    BUILD.mkdir(exist_ok=True)
    classes = BUILD / "classes"
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir()
    dex = BUILD / "dex"
    dex.mkdir(exist_ok=True)
    run("javac", "--release", "8", "-encoding", "UTF-8", "-cp", android, "-d", classes, *ROOT.joinpath("src").rglob("*.java"))
    run("java", "-cp", bindir / "lib/d8.jar", "com.android.tools.r8.D8", "--min-api", "17", "--lib", android, "--output", dex, *classes.rglob("*.class"))
    unsigned = BUILD / "unsigned.apk"
    run(aapt, "link", "-I", android, "--manifest", ROOT / "AndroidManifest.xml", "-A", ROOT / "assets", "-o", unsigned)
    with zipfile.ZipFile(unsigned, "a", compression=zipfile.ZIP_DEFLATED) as apk:
        apk.write(dex / "classes.dex", "classes.dex")
    aligned = BUILD / "aligned.apk"
    run(bindir / "zipalign", "-f", "4", unsigned, aligned)
    keystore = CACHE / "homeauto-debug.p12"
    if not keystore.exists():
        run("keytool", "-genkeypair", "-keystore", keystore, "-storepass", "android", "-keypass", "android", "-alias", "androiddebugkey", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=Homeauto Local Development")
        keystore.chmod(0o600)
    apk = BUILD / "homeauto-camera.apk"
    signer = bindir / "lib/apksigner.jar"
    run("java", "-jar", signer, "sign", "--ks", keystore, "--ks-pass", "pass:android", "--key-pass", "pass:android", "--min-sdk-version", "17", "--v1-signing-enabled", "true", "--v2-signing-enabled", "false", "--v3-signing-enabled", "false", "--out", apk, aligned)
    run("java", "-jar", signer, "verify", "--min-sdk-version", "17", apk)
    print("Built", apk, flush=True)
    if args.install:
        run(Path.home() / "Library/Caches/homeauto/platform-tools/adb", "install", "-r", apk)


if __name__ == "__main__":
    main()
