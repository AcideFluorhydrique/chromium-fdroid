#!/bin/bash
# Build one part of Chromium's toolchain inside a Debian container, using
# Debian's packages as the starting point (F-Droid's build server runs Debian).
#
# Usage (from the workspace that holds src/ and ci/):
#   toolchain_debian.sh clang|clang-hostsys|rust|rust-rustup|tools
#
# Writes pkg/<part>.tar.zst, the same artifact layout as toolchain.yml.
set -euo pipefail

part=$1
ws=$(pwd)
export DEBIAN_FRONTEND=noninteractive

# NO_APT=1: the packages are installed already (F-Droid's sudo: section, see
# fdroid/build.sh), so this script never needs root.
apt_install() {
  [ -n "${NO_APT:-}" ] && return 0
  for i in 1 2 3 4 5; do
    apt-get update -q -o Acquire::Retries=5 && apt-get install -y -q -o Acquire::Retries=5 "$@" && return
    echo "apt failed, retrying in 60s ($i/5)"; sleep 60
  done
  return 1
}

apt_install ca-certificates curl git python3 python3-setuptools xz-utils zstd file \
  build-essential clang lld llvm cmake ninja-build pkg-config zlib1g-dev
export HOST_CC=/usr/bin/clang HOST_CXX=/usr/bin/clang++
# No compiler-rt for desktop Linux on other CPUs, so their prebuilt sysroots
# are not downloaded (see patch_toolchain_scripts.py).
export OWN_NO_LINUX_RUNTIMES=1
# The checkout belongs to the runner user; git runs as root in the container.
git config --global --add safe.directory '*'
clang --version | head -1
gcc --version | head -1

# libxml2, zstd (and from 160 mimalloc) sources from upstream for clang's build.py (set as
# OWN_TOOLS_URL, which patch_toolchain_scripts.py makes build.py use). The
# Rust part runs build.py too (for Rust's LLVM): in fdroid/build.sh it does
# so in the tree the clang part patched, so both parts set it.
upstream_tools() {
  [ -n "${OWN_TOOLS_URL:-}" ] && return
  up=$ws/upstream-src
  mkdir -p "$up"
  xml=$(grep -oP "^LIBXML2_VERSION = '\K[^']+" src/tools/clang/scripts/build.py)
  zst=$(grep -oP "^ZSTD_VERSION = '\K[^']+" src/tools/clang/scripts/build.py)
  # libxml2 at its tag: GNOME's GitLab archive, or the same tag from GNOME's
  # GitHub mirror when gitlab.gnome.org's bot protection refuses (HTTP 618),
  # packed with the top directory build.py expects ($xml).
  if [ -s "$up/$xml.tar.gz" ]; then
    echo "$xml.tar.gz: downloaded already"
  elif ! curl -fsSL --retry 3 "https://gitlab.gnome.org/GNOME/libxml2/-/archive/${xml#libxml2-}/$xml.tar.gz" \
      -o "$up/$xml.tar.gz"; then
    echo "gitlab.gnome.org refused; libxml2 ${xml#libxml2-} from github.com/GNOME/libxml2"
    rm -rf "$up/xml-tmp" && mkdir -p "$up/xml-tmp"
    curl -fsSL --retry 5 "https://github.com/GNOME/libxml2/archive/refs/tags/${xml#libxml2-}.tar.gz" |
      tar -xzf - -C "$up/xml-tmp"
    mv "$up/xml-tmp"/* "$up/xml-tmp/$xml"
    tar -czf "$up/$xml.tar.gz" -C "$up/xml-tmp" "$xml"
    rm -rf "$up/xml-tmp"
  fi
  [ -s "$up/$zst.tar.gz" ] ||
    curl -fsSL --retry 3 "https://github.com/facebook/zstd/releases/download/v${zst#zstd-}/$zst.tar.gz" -o "$up/$zst.tar.gz"
  files="$xml.tar.gz $zst.tar.gz"
  # From 160 clang and lld link mimalloc. Google's copy is GitHub's archive
  # of the tag (see BuildMimalloc in build.py).
  mim=$(grep -oP "^MIMALLOC_VERSION = '\K[^']+" src/tools/clang/scripts/build.py || true)
  if [ -n "$mim" ]; then
    [ -s "$up/$mim.tar.gz" ] ||
      curl -fsSL --retry 3 "https://github.com/microsoft/mimalloc/archive/refs/tags/v${mim#mimalloc-}.tar.gz" -o "$up/$mim.tar.gz"
    files="$files $mim.tar.gz"
  fi
  for f in $files; do
    g=$(curl -fsSL "https://commondatastorage.googleapis.com/chromium-browser-clang/tools/$f" | sha256sum | cut -c1-64)
    u=$(sha256sum "$up/$f" | cut -c1-64)
    echo "$f upstream $u, Google's copy $g: $([ "$u" = "$g" ] && echo identical || echo "different (libxml2: repacked, compare the files)")"
  done
  export OWN_TOOLS_URL=file://$up
}

case "$part" in
clang|clang-hostsys)
  if [ "$part" = clang-hostsys ]; then
    # Build clang's host tools against this Debian system instead of
    # Chromium's prebuilt amd64 sysroot, with libxml2 and zstd from upstream.
    export OWN_HOST_SYSROOT=/
    apt_install libzstd-dev libxml2-dev
    upstream_tools
  fi
  # The Android NDK from F-Droid's sdkmanager, at the version Chromium pins
  # (or the one in $ANDROID_NDK, which fdroid/build.sh has linked already).
  if [ -z "${ANDROID_NDK:-}" ]; then
    apt_install sdkmanager
    ndk=$(grep -oP "'android_ndk_version': Str\('\d+@\K[0-9.]+" src/DEPS)
    echo "NDK $ndk"
    export ANDROID_HOME=$ws/android-sdk
    mkdir -p "$ANDROID_HOME"
    sdkmanager --sdk_root="$ANDROID_HOME" "ndk;$ndk"
    mkdir -p src/third_party/android_toolchain
    rm -rf src/third_party/android_toolchain/ndk
    ln -s "$ANDROID_HOME/ndk/$ndk" src/third_party/android_toolchain/ndk
  fi

  python3 ci/.github/scripts/patch_toolchain_scripts.py src
  python3 src/tools/clang/scripts/build.py \
    --disable-asserts \
    --host-cc="$HOST_CC" --host-cxx="$HOST_CXX" \
    --use-system-cmake \
    --without-fuchsia \
    --with-android \
    --with-ml-inliner-model=

  d=src/third_party/llvm-build/Release+Asserts
  "$d/bin/clang" --version | head -1
  # Newest glibc symbol versions the binaries need (Ubuntu 24.04 has 2.39).
  for b in clang lld llvm-ar; do
    [ -f "$d/bin/$b" ] && echo "$b needs $(objdump -T "$d/bin/$b" | grep -oP 'GLIBC_\K[0-9.]+' | sort -V | tail -1)" || true
  done
  mkdir -p pkg
  tar -C src -cf - "third_party/llvm-build/Release+Asserts/bin" \
    "third_party/llvm-build/Release+Asserts/lib/clang" \
    "third_party/llvm-build/Release+Asserts/cr_build_revision" | zstd -T0 -6 > pkg/clang.tar.zst
  ;;

rust|rust-rustup)
  apt_install libssl-dev libncurses-dev libzstd-dev
  if [ "$part" = rust-rustup ]; then
    # Stage0 (the beta rustc/cargo that bootstraps Rust) from Debian's rustup
    # instead of the tarballs build_rust.py and x.py download themselves.
    apt_install rustup
    rev=$(grep -oP "^RUST_REVISION = '\K[0-9a-f]+" src/tools/rust/update_rust.py)
    stage0=$(curl -fsSL "https://raw.githubusercontent.com/rust-lang/rust/$rev/src/stage0")
    date=$(grep -oP '^compiler_date=\K.+' <<<"$stage0")
    ver=$(grep -oP '^compiler_version=\K.+' <<<"$stage0")
    tc=$([ "$ver" = beta ] && echo "beta-$date" || echo "$ver")
    echo "stage0: $tc (rust $rev)"
    rustup --version
    rustup toolchain install "$tc" --profile minimal \
      --target aarch64-linux-android,armv7-linux-androideabi,i686-linux-android,x86_64-linux-android
    export OWN_STAGE0_DIR=$(rustup run "$tc" rustc --print sysroot)
    "$OWN_STAGE0_DIR/bin/rustc" -vV
    "$OWN_STAGE0_DIR/bin/cargo" -V
  fi
  # Debian's OpenSSL 3 and ncursesw instead of the CIPD prebuilts.
  multiarch=$(gcc -print-multiarch)
  ssl=$ws/debian-openssl
  rm -rf "$ssl" && mkdir -p "$ssl/lib" "$ssl/include"
  cp /usr/lib/$multiarch/libssl.a /usr/lib/$multiarch/libcrypto.a /usr/lib/$multiarch/libzstd.a "$ssl/lib/"
  cp -r /usr/include/openssl "$ssl/include/"
  cp /usr/include/$multiarch/openssl/* "$ssl/include/openssl/"
  # Debian's libcrypto.a is built with zstd support.
  export OWN_OPENSSL_DIR=$ssl OPENSSL_STATIC=1 OPENSSL_LIBS=ssl:crypto:zstd
  # Build the Rust host tools against this Debian system rather than
  # Chromium's prebuilt Debian 11 sysroot: Debian trixie's static libraries
  # need its glibc 2.41 (e.g. __isoc23_strtol).
  export OWN_HOST_SYSROOT=/
  nc=$ws/debian-ncursesw
  rm -rf "$nc" && mkdir -p "$nc/lib" "$nc/include"
  cp /usr/lib/$multiarch/libncursesw.a /usr/lib/$multiarch/libtinfo.a "$nc/lib/"
  cp /usr/include/{curses.h,ncurses.h,ncurses_dll.h,term.h,termcap.h,unctrl.h} "$nc/include/" 2>/dev/null || true
  [ -d /usr/include/ncursesw ] && cp -r /usr/include/ncursesw "$nc/include/"
  export OWN_NCURSESW_DIR=$nc
  ls "$ssl/lib" "$nc/lib"

  # build_rust.py builds Rust's LLVM with build.py, which takes libxml2 and
  # zstd from OWN_TOOLS_URL once patched (by this part or the clang part).
  upstream_tools
  python3 ci/.github/scripts/patch_toolchain_scripts.py src --rust
  python3 src/tools/rust/build_rust.py --build-bindgen --build-crubit --skip-test

  d=src/third_party/rust-toolchain
  for f in "$d"/bin/*; do [ -L "$f" ] || strip "$f" || true; done
  "$d/bin/rustc" -vV
  mkdir -p pkg
  tar -C src -cf - third_party/rust-toolchain | zstd -T0 -6 > pkg/rust.tar.zst
  if [ -n "${OWN_STAGE0_DIR:-}" ]; then
    # Show that the stage0 x.py used was the rustup one, not a download.
    ls src/third_party/rust-src/build/cache 2>/dev/null || echo "no x.py download cache"
  fi
  ;;

tools)
  gn_rev=$(grep -oP "'gn_version': 'git_revision:\K[0-9a-f]+" src/DEPS)
  ninja_ver=$(grep -oP "'ninja_version': 'version:[0-9]+@\K[0-9]+\.[0-9]+\.[0-9]+" src/DEPS)
  node_ver=$(grep -oP '^NODE_VERSION="\Kv[0-9.]+' src/third_party/node/update_node_binaries)
  echo "gn $gn_rev / ninja $ninja_ver / node $node_ver"
  out=$ws/out

  git clone -q --depth 1 -b "v$ninja_ver" https://github.com/ninja-build/ninja.git ninja-src
  (cd ninja-src && CXX="$HOST_CXX" python3 configure.py --bootstrap)
  install -D -m755 ninja-src/ninja "$out/third_party/ninja/ninja"

  git clone -q https://gn.googlesource.com/gn gn-src
  (cd gn-src && git checkout -q "$gn_rev" \
    && extra="" && { python3 build/gen.py --help | grep -q -- --allow-warnings && extra=--allow-warnings || true; } \
    && CC=gcc CXX=g++ AR=ar CXXFLAGS=-Wno-comment python3 build/gen.py $extra \
    && "$out/third_party/ninja/ninja" -C out gn)
  install -D -m755 gn-src/out/gn "$out/buildtools/linux64/gn"

  curl -fsSL "https://nodejs.org/dist/$node_ver/node-$node_ver.tar.gz" | tar -xz
  prefix="$out/third_party/node/linux/node-linux-x64"
  # V8's turboshaft files need up to ~3 GB each with g++ -O3: one job per 3 GB
  # (23 jobs in a 26 GB build VM ran out of memory).
  node_jobs=$(awk '/^MemTotal:/ { print int($2 / 3145728) }' /proc/meminfo)
  [ "$node_jobs" -ge 1 ] || node_jobs=1
  [ "$node_jobs" -le "${JOBS:-$(nproc)}" ] || node_jobs=${JOBS:-$(nproc)}
  (cd "node-$node_ver" && ./configure --prefix="$prefix" && make -j"$node_jobs" install)
  rm -f "$prefix/bin/corepack"
  "$prefix/bin/node" --version

  mkdir -p pkg
  tar -C "$out" -cf - . | zstd -T0 -6 > pkg/tools.tar.zst
  ;;
esac
ls -lh pkg
