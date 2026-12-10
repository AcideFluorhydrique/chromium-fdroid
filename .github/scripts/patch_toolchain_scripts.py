#!/usr/bin/env python3
"""Make Chromium's toolchain build scripts fail instead of downloading
prebuilt compilers or CMake, so a run that succeeds really used the host
toolchain.

Usage: patch_toolchain_scripts.py <chromium src dir> [--rust]
"""

import os
import sys


def patch(path, old, new):
    with open(path) as f:
        s = f.read()
    # fdroid/build.sh builds clang and Rust in one tree, and both run this
    # script: a patch already applied is left as it is.
    if new in s:
        print(f'already patched {path}: {old.splitlines()[0]!r}')
        return
    if s.count(old) != 1:
        sys.exit(f'{path}: expected exactly one occurrence of {old!r}')
    with open(path, 'w') as f:
        f.write(s.replace(old, new))
    print(f'patched {path}: {old.splitlines()[0]!r}')


def main():
    src = sys.argv[1]
    build_py = os.path.join(src, 'tools/clang/scripts/build.py')

    patch(
        build_py,
        'def DownloadPinnedClang():\n',
        'def DownloadPinnedClang():\n'
        "  raise RuntimeError('prebuilt pinned clang is disabled')\n\n\n"
        'def _UnusedDownloadPinnedClang():\n',
    )
    # Cloning LLVM and Rust (several GB each) and fetching their submodules
    # and cherry-picks can break off mid-transfer ("error: N bytes of body
    # are still expected"), and CheckoutGitRepo does not retry. Retry those
    # git network commands, as build.py's GitOutputWithRetry does for its
    # own. A failed git clone removes the directory it made.
    patch(
        build_py,
        '  if subprocess.call(command, env=env, shell=True) == 0:\n'
        '    return True\n',
        "  net = isinstance(command, str) and re.match(\n"
        "      r'git (-C \\S+ )?(clone|fetch|submodule update)\\b', command)\n"
        "  for i in range(5 if net else 1):\n"
        "    if i:\n"
        "      print(f'Failed; retrying in {60 * i} s.')\n"
        "      time.sleep(60 * i)\n"
        "    if subprocess.call(command, env=env, shell=True) == 0:\n"
        "      return True\n",
    )
    patch(
        build_py,
        'def AddCMakeToPath():\n',
        'def AddCMakeToPath():\n'
        '  return\n\n\n'
        'def _UnusedAddCMakeToPath():\n',
    )
    # riscv64 runtimes target Android API 37, which the stable NDK on the
    # runner does not have yet. Chromium for arm64 phones does not need them.
    patch(
        build_py,
        "['aarch64', 'arm', 'i686', 'riscv64', 'x86_64']",
        "['aarch64', 'arm', 'i686', 'x86_64']",
    )

    # With OWN_HOST_SYSROOT set (toolchain_debian.sh sets it to / for the
    # Rust build), host tools are built against that system instead of
    # Chromium's prebuilt Debian sysroot, so Debian's own static libraries
    # (OpenSSL, ncursesw) link.
    patch(
        build_py,
        'def DownloadDebianSysroot(platform_name, skip_download=False):\n',
        'def DownloadDebianSysroot(platform_name, skip_download=False):\n'
        "  if platform_name == 'amd64' and os.environ.get('OWN_HOST_SYSROOT'):\n"
        "    return os.environ['OWN_HOST_SYSROOT']\n"
        "  if platform_name != 'amd64' and os.environ.get('OWN_NO_LINUX_RUNTIMES'):\n"
        "    return None\n",
    )
    # With OWN_NO_LINUX_RUNTIMES set, skip compiler-rt for desktop Linux on
    # i386/armv7/arm64/riscv64: an Android APK does not use them, and they are
    # the only reason the other prebuilt Debian sysroots are downloaded.
    patch(
        build_py,
        "  elif sys.platform == 'win32':\n"
        "    sysroot = os.path.dirname(os.path.dirname(GetWinSDKDir()))\n",
        "    if os.environ.get('OWN_NO_LINUX_RUNTIMES'):\n"
        "      for t in ('i386-unknown-linux-gnu', 'armv7-unknown-linux-gnueabihf',\n"
        "                'aarch64-unknown-linux-gnu', 'riscv64-unknown-linux-gnu'):\n"
        "        runtimes_triples_args.pop(t, None)\n"
        "  elif sys.platform == 'win32':\n"
        "    sysroot = os.path.dirname(os.path.dirname(GetWinSDKDir()))\n",
    )

    # With OWN_TOOLS_URL set (e.g. file:///.../upstream-src), libxml2 and zstd
    # (and mimalloc from Chromium 160) are taken from there: tarballs
    # downloaded from their upstream projects instead of the copies on
    # Google's storage. toolchain_debian.sh downloads one for each
    # *_VERSION in build.py.
    if os.environ.get('OWN_TOOLS_URL'):
        old = "DownloadAndUnpack(CDS_URL + '/tools/' + zip_name, dirs.unzip_dir)"
        new = "DownloadAndUnpack(os.environ['OWN_TOOLS_URL'] + '/' + zip_name, dirs.unzip_dir)"
        with open(build_py) as f:
            text = f.read()
        if text.count(new) >= 2 and old not in text:
            print(f'already patched {build_py}: {text.count(new)} third-party sources from OWN_TOOLS_URL')
        elif text.count(old) < 2:
            sys.exit(f'{build_py}: expected the libxml2 and zstd downloads')
        else:
            n = text.count(old)
            with open(build_py, 'w') as f:
                f.write(text.replace(old, new))
            print(f'patched {build_py}: {n} third-party sources from OWN_TOOLS_URL')

    if '--rust' in sys.argv[2:]:
        patch(
            os.path.join(src, 'tools/rust/build_rust.py'),
            "        '--without-zstd',\n",
            "        '--without-zstd',\n"
            "        '--host-cc=' + os.environ['HOST_CC'],\n"
            "        '--host-cxx=' + os.environ['HOST_CXX'],\n",
        )
        # Until 159 Chromium only needs cc_bindings_from_rs; rs_bindings_from_cc
        # also needs Abseil and nothing in Chromium uses it. From 160 there is
        # no switch: build_crubit.py builds both (Abseil from source, as
        # upstream), and build/rust/rust_api_from_cpp.gni uses
        # rs_bindings_from_cc.
        crubit = os.path.join(src, 'tools/rust/build_crubit.py')
        if 'ENABLE_BUILDING_RS_BINDINGS_FROM_CC' in open(crubit).read():
            patch(crubit, 'ENABLE_BUILDING_RS_BINDINGS_FROM_CC = True\n',
                  'ENABLE_BUILDING_RS_BINDINGS_FROM_CC = False\n')
        # With OWN_NCURSESW_DIR set (e.g. to Debian's libncurses-dev, see
        # toolchain_debian.sh), use it instead of the CIPD static build.
        patch(
            os.path.join(src, 'tools/rust/build_bindgen.py'),
            'def FetchNcurseswLibrary():\n',
            'def FetchNcurseswLibrary():\n'
            "    if os.environ.get('OWN_NCURSESW_DIR'):\n"
            "        return os.environ['OWN_NCURSESW_DIR']\n",
        )
        # The prebuilt OpenSSL 1.1.1 from CIPD is older than what curl-sys
        # in cargo needs; use the OpenSSL 3 that chromium-toolchain.yml
        # builds from source against the same Debian sysroot.
        patch(
            os.path.join(src, 'tools/rust/build_rust.py'),
            'def AddOpenSSLToEnv():\n',
            'def AddOpenSSLToEnv():\n'
            "    os.environ['OPENSSL_DIR'] = os.environ['OWN_OPENSSL_DIR']\n\n\n"
            'def _UnusedAddOpenSSLToEnv():\n',
        )
        # With OWN_STAGE0_DIR set (a rustup toolchain, e.g. from Debian's
        # rustup, at the version in src/stage0), use it as the stage0 compiler
        # and the beta sysroot instead of downloading Rust's tarballs.
        if os.environ.get('OWN_STAGE0_DIR'):
            br = os.path.join(src, 'tools/rust/build_rust.py')
            patch(br, "def FetchBetaPackage(name, triple=None):\n",
                  "def FetchBetaPackage(name, triple=None):\n"
                  "    if os.environ.get('OWN_STAGE0_DIR'):\n"
                  "        return None\n"
                  "    return _UnusedFetchBetaPackage(name, triple)\n\n\n"
                  "def _UnusedFetchBetaPackage(name, triple=None):\n")
            patch(br, "def InstallRustBetaSysroot(target_triples):\n",
                  "def InstallRustBetaSysroot(target_triples):\n"
                  "    if os.environ.get('OWN_STAGE0_DIR'):\n"
                  "        if os.path.exists(RUST_BETA_SYSROOT_DIR):\n"
                  "            RmTree(RUST_BETA_SYSROOT_DIR)\n"
                  "        shutil.copytree(os.environ['OWN_STAGE0_DIR'], RUST_BETA_SYSROOT_DIR, symlinks=True)\n"
                  "        return\n")
            patch(br, "            cargo_bin = os.path.join(path, 'cargo', 'bin', 'cargo')\n",
                  "            cargo_bin = os.path.join(os.environ['OWN_STAGE0_DIR'], 'bin', 'cargo')\n")
            d = os.environ['OWN_STAGE0_DIR']
            patch(os.path.join(src, 'tools/rust/config.toml.template'), '[build]\n',
                  f'[build]\nrustc = "{d}/bin/rustc"\ncargo = "{d}/bin/cargo"\n')


if __name__ == '__main__':
    main()
