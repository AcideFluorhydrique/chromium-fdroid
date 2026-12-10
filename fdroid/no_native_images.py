#!/usr/bin/env python3
"""Make the Android build run every Java tool on the JVM, never a GraalVM
native-image.

Usage: no_native_images.py <chromium src dir>

On linux-x64 hosts Chromium runs GraalVM native-images of its Java build
tools: javac (bin/javac-graalvm in its JDK), d8 and r8
(third_party/r8/cipd/bin/), javac with Error Prone and NullAway
(third_party/android_build_tools/error_prone/cipd/error_prone), turbine,
kotlinc, signflinger and (from 160) lint. Google builds them from the jars; the F-Droid build
replaces those jars (fdroid/java_tools.py, build_tools_maven.py) and does not
sync the native-images, so it takes the path these scripts take on every other
host:

  build/android/gyp/*.py, build/android/java_home.py (160+)
                          each test for a linux-x64 host
                          (sys.platform == 'linux' and
                          platform.machine() == 'x86_64') becomes False;
  build/config/android/*.gni
                          use_native_image_inputs = false, which lists the
                          jars and the JDK as inputs, and the variables that
                          name a native-image point to the jar it was built
                          from (GN inputs only; nothing runs them).

turbine, kotlinc and signflinger are handled where those jars are replaced
(build_tools_maven.py, java_tools.py); this runs after them and then checks
that no native-image is left as an input or a code path.
"""

import glob
import os
import re
import sys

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
]

# What must not be left in the .gni files afterwards. The turbine binary stays
# named inside `if (_use_turbine_binary)`, which build_tools_maven.py turns off.
GNI_LEFT = re.compile(r'graalvm"|"//third_party/r8/cipd/bin/|/error_prone/cipd/error_prone"'
                      r'|^use_native_image_inputs = (?!false)', re.M)


def python_files(src):
    """The build scripts that pick a native-image: build/android/gyp, and from
    160 build/android/java_home.py (IS_LINUX_X64, used by build_utils)."""
    paths = glob.glob(os.path.join(src, 'build/android/gyp/**/*.py'), recursive=True)
    paths += glob.glob(os.path.join(src, 'build/android/java_home.py'))
    return sorted(p for p in paths if not p.endswith('_test.py') and '/test/' not in p)


def main():
    src = sys.argv[1]
    changed = []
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
    if not changed:
        sys.exit('no native-image use found: has Chromium changed how it picks them?')
    print('no_native_images: ' + ', '.join(changed))


if __name__ == '__main__':
    main()
