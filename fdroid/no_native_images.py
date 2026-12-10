#!/usr/bin/env python3
"""Make the Android build run every Java tool on the JVM, never a GraalVM
native-image.

Usage: no_native_images.py <chromium src dir>

On linux-x64 hosts Chromium runs GraalVM native-images of its Java build
tools: javac (bin/javac-graalvm in its JDK), d8 and r8
(third_party/r8/cipd/bin/), javac with Error Prone and NullAway
(third_party/android_build_tools/error_prone/cipd/error_prone), turbine,
kotlinc, signflinger and (from 160) lint and the bytecode rewriter. Google builds them from the jars; the F-Droid build
replaces those jars (fdroid/java_tools.py, build_tools_maven.py) and does not
sync the native-images, so it takes the path these scripts take on every other
host:

  build/android/gyp/*.py, build/android/java_home.py (160+)
                          each test for a linux-x64 host
                          (sys.platform == 'linux' and
                          platform.machine() == 'x86_64') becomes False;
  third_party/jdk/javap.sh (160+)
                          runs the JDK's javap, not jdk-tools-graalvm;
  build/config/android/*.gni
                          use_native_image_inputs = false, which lists the
                          jars and the JDK as inputs, and the variables that
                          name a native-image point to the jar it was built
                          from (GN inputs only; nothing runs them).

turbine, kotlinc and signflinger are handled where those jars are replaced
(build_tools_maven.py, java_tools.py); this runs after them and then checks
that no native-image is left as an input or a code path.

From 160 the bytecode rewriters (trace_event_adder, location_rewriter,
system_load_library_remover) come as a CIPD package, a native-image plus the
fat jar it is built from (build/android/bytecode/3pp/3pp.py), which prebuild
removes. This builds that jar the way 3pp.py does: the sources in
build/android/bytecode/java and StoredZipWriter, compiled against the ASM jar
that maven_libs.py put in place, with ASM's classes bundled in.
"""

import glob
import os
import re
import subprocess
import sys
import tempfile
import zipfile

LINUX_X64 = re.compile(r"sys\.platform == 'linux'(\s+and\s+)platform\.machine\(\) == 'x86_64'")

GNI_SUBS = [
    # build/config/android/jdk.gni (159+)
    (r'^use_native_image_inputs = host_os == "linux" && host_cpu == "x64"$',
     'use_native_image_inputs = false  # F-Droid build: no GraalVM native-images'),
    # jdk.gni: javac-graalvm in the JDK (158: $android_jdk_home, 159: $_native_image_jdk_home);
    # from 160 jdk-tools-graalvm (javac, javap and jdeps in one binary)
    (r'"(\$\w+)/bin/(?:javac|jdk-tools)-graalvm"', r'"\1/bin/javac"'),
    # internal_rules.gni: chrome_d8 / chrome_r8 (159), custom_d8 (158)
    (r'^(_\w+_binary_path =\s*)"//third_party/r8/cipd/bin/\w+"$', r'\1"//third_party/r8/cipd/lib/r8.jar"'),
    # internal_rules.gni: javac + Error Prone + NullAway (159)
    (r'^(_error_prone_native_image =\s*)"//third_party/android_build_tools/error_prone/cipd/error_prone"$',
     r'\1"//third_party/android_build_tools/error_prone/cipd/error_prone_core.jar"'),
    # internal_rules.gni: lint (160). The build runs no lint
    # (android_static_analysis = "off"); this keeps lint.py's inputs to the jar
    # should it run.
    (r'^(\s*_native_lint_path =\s*)"//third_party/android_build_tools/lint/cipd/bin/lint-graalvm"$',
     r'\1"//third_party/android_build_tools/lint/cipd/lint.jar"'),
    (r'^(\s*_use_native_lint = )_lint_jar_path == _default_lint_jar_path$',
     r'\1false  # F-Droid build: no GraalVM native-images'),
    # internal_rules.gni: the bytecode rewriter (160). The jar and the JDK are
    # added under `if (!use_native_image_inputs)`.
    (r'^(bytecode_rewriter_inputs = native_image_java_paths_for_inputs) \+\s*'
     r'\[ "//build/android/bytecode/cipd/bytecode_rewriter" \]$',
     r'\1  # F-Droid build: no GraalVM native-images'),
]

# What must not be left in the .gni files afterwards. The turbine binary stays
# named inside `if (_use_turbine_binary)`, which build_tools_maven.py turns off.
GNI_LEFT = re.compile(r'graalvm"|"//third_party/r8/cipd/bin/|/error_prone/cipd/error_prone"'
                      r'|"//build/android/bytecode/cipd/bytecode_rewriter"'
                      r'|^use_native_image_inputs = (?!false)', re.M)


def python_files(src):
    """The build scripts that pick a native-image: build/android/gyp, and from
    160 build/android/java_home.py (IS_LINUX_X64, used by build_utils)."""
    paths = glob.glob(os.path.join(src, 'build/android/gyp/**/*.py'), recursive=True)
    paths += glob.glob(os.path.join(src, 'build/android/java_home.py'))
    return sorted(p for p in paths if not p.endswith('_test.py') and '/test/' not in p)


JAVAP_SH = 'third_party/jdk/javap.sh'
JAVAP_GRAALVM = '"Linux x86_64") exec "$jdk_home/bin/jdk-tools-graalvm" javap "$@" ;;'
JAVAP_JVM = '"Linux x86_64") exec "$jdk_home/bin/javap" "$@" ;;  # F-Droid build: no GraalVM native-images'


def javap_sh(src):
    """third_party/jdk/javap.sh (160+), which jni_zero runs on android.jar:
    the JDK's javap on linux-x64 too. Returns what it did, or None."""
    path = os.path.join(src, JAVAP_SH)
    if not os.path.exists(path):
        return None
    s = open(path).read()
    if JAVAP_JVM in s:
        return None
    if s.count(JAVAP_GRAALVM) != 1:
        sys.exit(f'{path}: the linux-x64 line is not as expected: has it changed?')
    with open(path, 'w') as f:
        f.write(s.replace(JAVAP_GRAALVM, JAVAP_JVM))
    return JAVAP_SH


def bytecode_rewriter(src):
    """build/android/bytecode/cipd/bytecode_rewriter.jar (160+), as 3pp.py
    builds it. Returns what it did, or None before 160."""
    base = os.path.join(src, 'build/android/bytecode')
    if not os.path.exists(os.path.join(base, '3pp/3pp.py')):
        return None
    three_pp = open(os.path.join(base, '3pp/3pp.py')).read()
    main_class = re.search(r"^_MAIN_CLASS = '([\w.]+)'$", three_pp, re.M)
    asm_rel = re.search(r"^_ASM_JAR = '([\w./-]+)'$", three_pp, re.M)
    if not main_class or not asm_rel:
        sys.exit(f'{base}/3pp/3pp.py: _MAIN_CLASS or _ASM_JAR not found: has it changed?')
    asm = os.path.join(src, asm_rel[1])
    if not os.path.exists(asm):
        sys.exit(f'bytecode_rewriter: {asm} is missing (maven_libs.py puts it there)')
    javas = sorted(glob.glob(os.path.join(base, 'java/**/*.java'), recursive=True))
    javas.append(os.path.join(src, 'build/android/java/src/org/chromium/build/StoredZipWriter.java'))
    javac = os.path.join(src, 'third_party/jdk/current/bin/javac')
    out = os.path.join(base, 'cipd/bytecode_rewriter.jar')
    with tempfile.TemporaryDirectory() as classes:
        subprocess.run([javac, '--release', '17', '-nowarn', '-cp', asm, '-d', classes] + javas,
                       check=True)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        entries = {'META-INF/MANIFEST.MF':
                   f'Manifest-Version: 1.0\nMain-Class: {main_class[1]}\n'.encode()}
        for path in sorted(glob.glob(os.path.join(classes, '**/*'), recursive=True)):
            if os.path.isfile(path):
                entries[os.path.relpath(path, classes)] = open(path, 'rb').read()
        with zipfile.ZipFile(asm) as z:
            for info in z.infolist():
                name = info.filename
                if info.is_dir() or name.startswith('META-INF/') or name == 'module-info.class':
                    continue
                entries.setdefault(name, z.read(info))
        # Fixed order and timestamps, so the jar is the same on every build.
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data in entries.items():
                z.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data,
                           compress_type=zipfile.ZIP_DEFLATED)
    return (f'{os.path.relpath(out, src)} (built from {len(javas)} sources '
            f'and {asm_rel[1]}, {len(entries)} entries)')


def main():
    src = sys.argv[1]
    changed = []
    for done in (bytecode_rewriter(src), javap_sh(src)):
        if done:
            changed.append(done)
    for path in python_files(src):
        s = open(path).read()
        new, n = LINUX_X64.subn('False', s)
        if n:
            with open(path, 'w') as f:
                f.write(new)
            changed.append(f'{os.path.relpath(path, src)} ({n})')
    for path in sorted(glob.glob(os.path.join(src, 'build/config/android/*.gni'))):
        s = open(path).read()
        new, total = s, 0
        for pattern, repl in GNI_SUBS:
            new, n = re.subn(pattern, repl, new, flags=re.M)
            total += n
        if total:
            with open(path, 'w') as f:
                f.write(new)
            changed.append(f'{os.path.relpath(path, src)} ({total})')
        left = GNI_LEFT.findall(new)
        if left:
            sys.exit(f'{path}: native-image references left: {left}')

    left = []
    for path in python_files(src):
        s = open(path).read()
        if re.search(r"platform\.machine\(\) == 'x86_64'", s):
            left.append(os.path.relpath(path, src))
    if left:
        sys.exit('a linux-x64 test this does not recognize is left in: ' + ' '.join(sorted(left)))
    # Shell wrappers that name a native-image (javap.sh was one in 160).
    left = []
    for path in sorted(glob.glob(os.path.join(src, 'build/**/*.sh'), recursive=True)
                       + glob.glob(os.path.join(src, 'third_party/jdk/*.sh'))):
        if '/3pp/' not in path and re.search(r'graalvm(?!.*F-Droid build)', open(path).read()):
            left.append(os.path.relpath(path, src))
    if left:
        sys.exit('a shell script that runs a GraalVM native-image is left: ' + ' '.join(left))
    if not changed:
        sys.exit('no native-image use found: has Chromium changed how it picks them?')
    print('no_native_images: ' + ', '.join(changed))


if __name__ == '__main__':
    main()
