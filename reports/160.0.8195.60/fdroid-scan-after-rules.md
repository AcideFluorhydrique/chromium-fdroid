## fdroid scanner: 5105 findings (4981 problems reported)

0 scandelete rules applied, 0 files deleted; 7 scanignore rules applied, 9 files accepted.

| category | count | size |
|---|---:|---:|
| Non-free dependency references (Play services, Firebase, ML Kit, unknown Maven repos) | 123 | 3.6 MB |
| Prebuilt Java/Android libraries (androidx, android_deps) | 363 | 174.1 MB |
| Toolchains, SDKs and build tools | 4612 | 6.1 GB |
| Test, fuzzing, benchmark and example data | 0 | 0 B |
| Other | 7 | 51.5 MB |

### "Other" by directory (top 60 by count)

| directory | count | size | kinds |
|---|---:|---:|---|
| `ui/file_manager` | 2 | 89.0 KB | WebAssembly binary file 2 |
| `build/android` | 1 | 12.4 MB | binary 1 |
| `third_party/arcore-android-sdk-client/cipd` | 1 | 359.5 KB | Android AAR library 1 |
| `third_party/devtools-frontend/src` | 1 | 15.2 MB | binary 1 |
| `third_party/gperf/cipd` | 1 | 481.5 KB | binary 1 |
| `third_party/typescript/linux-amd64` | 1 | 23.0 MB | binary 1 |

### By kind

| kind | count | size |
|---|---:|---:|
| shared library | 3807 | 1.8 GB |
| Java JAR file | 319 | 681.6 MB |
| binary | 263 | 3.1 GB |
| Android AAR library | 257 | 120.1 MB |
| static library | 192 | 348.3 MB |
| executable binary, possibly code | 122 | 163.7 MB |
| usual suspect '(?<!org.microg.gms:)play-services' | 50 | 1.4 MB |
| usual suspect 'com.google.android.gms(?!.(oss-licenses-plugin\|strict-version-matcher-plugin))' | 44 | 1.3 MB |
| gzip file archive | 8 | 68.6 MB |
| usual suspect 'com.google.mlkit' | 8 | 224.3 KB |
| usual suspect 'com(\.google)?\.firebase[.:](?!firebase-jobdispatcher\|geofire-java)' | 7 | 221.4 KB |
| ZIP file archive | 5 | 107.5 MB |
| dependency file without lock | 5 | 2.6 KB |
| WebAssembly binary file | 4 | 1.5 MB |
| usual suspect 'com.google.android.libraries(?!.mapsplatform.secrets-gradle-plugin)' | 2 | 73.2 KB |
| usual suspect 'com.google.android.play:app-update' | 2 | 73.2 KB |
| usual suspect 'com.google.android.play:feature-delivery' | 2 | 73.2 KB |
| usual suspect 'com.google.android.play:review' | 2 | 73.2 KB |
| usual suspect 'androidx.credentials:credentials-play-services-auth' | 2 | 66.8 KB |
| unknown maven repo 'https://androidx.dev/snapshots/builds/17071547/artifacts/repository' | 2 | 66.8 KB |
| unknown maven repo 'https://jcenter.bintray.com' | 1 | 11.4 KB |
| unknown maven repo 'http://oss.sonatype.org/content/repositories/snapshots' | 1 | 3.8 KB |

### All findings by directory (top 60 by count)

| directory | count | size | kinds |
|---|---:|---:|---|
| `build/linux` | 1920 | 95.4 MB | shared library 1906, static library 6, gzip file archive 6 |
| `third_party/android_toolchain/ndk` | 1778 | 922.0 MB | shared library 1631, static library 119, binary 27 |
| `third_party/android_sdk/public` | 407 | 1.0 GB | Java JAR file 140, executable binary, possibly code 118, shared library 92 |
| `third_party/androidx/cipd` | 218 | 91.5 MB | Android AAR library 197, Java JAR file 16, usual suspect '(?<!org.microg.gms:)play-services' 2 |
| `third_party/android_deps/cipd` | 196 | 84.4 MB | Java JAR file 89, Android AAR library 59, usual suspect '(?<!org.microg.gms:)play-services' 19 |
| `third_party/depot_tools/.cipd_bin` | 121 | 1.0 GB | shared library 60, binary 59, executable binary, possibly code 2 |
| `third_party/llvm-build/Release+Asserts` | 90 | 401.4 MB | static library 61, binary 16, shared library 13 |
| `third_party/jdk/current` | 77 | 256.4 MB | shared library 40, binary 34, executable binary, possibly code 1 |
| `third_party/jdk11/current` | 77 | 221.8 MB | shared library 38, binary 37, Java JAR file 1 |
| `third_party/kotlinc/current` | 55 | 172.5 MB | Java JAR file 54, binary 1 |
| `third_party/android_deps` | 46 | 1.6 MB | usual suspect 'com.google.android.gms(?!.(oss-licenses-plugin\|strict-version-matcher-plugin))' 18, usual suspect '(?<!org.microg.gms:)play-services' 18, usual suspect 'com.google.mlkit' 3 |
| `third_party/rust-toolchain/lib` | 27 | 614.5 MB | shared library 18, dependency file without lock 5, static library 2 |
| `third_party/android_build_tools/lint` | 11 | 389.8 MB | shared library 8, Java JAR file 2, binary 1 |
| `third_party/rust-toolchain/bin` | 11 | 247.5 MB | binary 11 |
| `third_party/arcore-android-sdk/src` | 10 | 20.5 KB | usual suspect '(?<!org.microg.gms:)play-services' 4, usual suspect 'com.google.android.gms(?!.(oss-licenses-plugin\|strict-version-matcher-plugin))' 3, usual suspect 'com.google.mlkit' 2 |
| `third_party/cardboard/src` | 6 | 17.1 KB | usual suspect 'com.google.android.gms(?!.(oss-licenses-plugin\|strict-version-matcher-plugin))' 3, usual suspect '(?<!org.microg.gms:)play-services' 3 |
| `third_party/androidx` | 4 | 133.7 KB | usual suspect '(?<!org.microg.gms:)play-services' 2, usual suspect 'androidx.credentials:credentials-play-services-auth' 1, unknown maven repo 'https://androidx.dev/snapshots/builds/17071547/artifacts/repository' 1 |
| `third_party/libaddressinput/src` | 4 | 4.6 KB | usual suspect 'com.google.android.gms(?!.(oss-licenses-plugin\|strict-version-matcher-plugin))' 2, usual suspect '(?<!org.microg.gms:)play-services' 2 |
| `third_party/r8/cipd` | 4 | 155.6 MB | binary 2, Java JAR file 2 |
| `buildtools/android` | 3 | 6.3 MB | Java JAR file 2, binary 1 |
| `third_party/android_build_tools/bazel_tools` | 3 | 514.5 KB | binary 3 |
| `third_party/android_build_tools/error_prone` | 3 | 80.3 MB | Java JAR file 2, binary 1 |
| `third_party/android_build_tools/signflinger` | 2 | 18.9 MB | binary 1, Java JAR file 1 |
| `third_party/android_system_sdk/cipd` | 2 | 52.2 MB | Java JAR file 2 |
| `third_party/node/linux` | 2 | 200.9 MB | gzip file archive 1, binary 1 |
| `third_party/node/node_modules` | 2 | 12.5 MB | WebAssembly binary file 1, gzip file archive 1 |
| `third_party/r8` | 2 | 32.7 KB | Java JAR file 2 |
| `third_party/turbine/cipd` | 2 | 22.9 MB | binary 1, Java JAR file 1 |
| `ui/file_manager` | 2 | 89.0 KB | WebAssembly binary file 2 |
| `build/android` | 1 | 12.4 MB | binary 1 |
| `buildtools/linux64-format` | 1 | 3.6 MB | binary 1 |
| `buildtools/linux64` | 1 | 3.2 MB | binary 1 |
| `buildtools/third_party` | 1 | 40.6 MB | binary 1 |
| `third_party/android_build_tools/aapt2` | 1 | 5.4 MB | binary 1 |
| `third_party/android_build_tools/bundletool` | 1 | 31.0 MB | Java JAR file 1 |
| `third_party/android_build_tools/error_prone_javac` | 1 | 2.7 MB | Java JAR file 1 |
| `third_party/android_build_tools/manifest_merger` | 1 | 36.6 MB | Java JAR file 1 |
| `third_party/android_build_tools/protoc` | 1 | 10.0 MB | binary 1 |
| `third_party/aosp_dalvik/cipd` | 1 | 912.4 KB | Java JAR file 1 |
| `third_party/arcore-android-sdk-client/cipd` | 1 | 359.5 KB | Android AAR library 1 |
| `third_party/depot_tools` | 1 | 25.6 MB | binary 1 |
| `third_party/devtools-frontend/src` | 1 | 15.2 MB | binary 1 |
| `third_party/gperf/cipd` | 1 | 481.5 KB | binary 1 |
| `third_party/libwebp/src` | 1 | 11.4 KB | unknown maven repo 'https://jcenter.bintray.com' 1 |
| `third_party/llvm-libclang/lib` | 1 | 104.7 MB | shared library 1 |
| `third_party/ninja` | 1 | 406.7 KB | binary 1 |
| `third_party/rust-toolchain/libexec` | 1 | 2.0 MB | binary 1 |
| `third_party/tflite/src` | 1 | 3.8 KB | unknown maven repo 'http://oss.sonatype.org/content/repositories/snapshots' 1 |
| `third_party/typescript/linux-amd64` | 1 | 23.0 MB | binary 1 |
