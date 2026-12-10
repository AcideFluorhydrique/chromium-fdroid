## Flagged files and the chrome_public_apk build graph

172 scandelete rules cover 66119 flagged files that the build does not read.

| category | read by build | size | not read | size |
|---|---:|---:|---:|---:|
| test | 0 | 0 B | 62615 | 950.1 MB |
| other | 12 | 51.5 MB | 3504 | 9.9 GB |
| toolchain | 47 | 1.0 GB | 4565 | 5.0 GB |
| java | 194 | 81.7 MB | 169 | 92.4 MB |
| nonfree | 1 | 10.4 KB | 122 | 3.6 MB |

### Test/other files the build reads (need a decision)

| directory | count | size | kinds |
|---|---:|---:|---|
| `components/language` | 3 | 18.0 KB | binary 3 |
| `base/android` | 2 | 19.7 KB | DexClassLoader 2 |
| `build/android` | 1 | 12.4 MB | binary 1 |
| `(top level)` | 1 | 452 B | dependency file without lock 1 |
| `third_party/arcore-android-sdk-client/cipd` | 1 | 359.5 KB | Android AAR library 1 |
| `third_party/devtools-frontend/src` | 1 | 15.2 MB | binary 1 |
| `third_party/gperf/cipd` | 1 | 481.5 KB | binary 1 |
| `third_party/rust/chromium_crates_io` | 1 | 1.0 KB | binary 1 |
| `third_party/typescript/linux-amd64` | 1 | 23.0 MB | binary 1 |
