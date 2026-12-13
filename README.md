# OpenGate Android Pixel — custom build

Download the Android APK from [Releases](https://github.com/interlandim/opengate-android-pixel/releases/latest). Public downloads require no GitHub account.

This is a local modification of OpenGate Studio v0.3.2-alpha, adding an optional **A7S III firmware 5.01** dead/hot-pixel correction checkbox. The original interface and presets are retained. It adds no FX2 support.

Based on [OpenGate Studio](https://github.com/jeromykovatana/opengate-studio) by Jeromy Kovatana and [Arcane Lantern](https://github.com/ArcaneLantern)'s work. Pixel correction by **Maximapple**; Sony-PMCA-RE by **ma1co**. Copyright and license notices are preserved in the source and THIRD_PARTY_NOTICES.md. This custom build is not an official release or endorsement by those authors or Sony.

## Use

Download the APK from a release, then open it in Android Files / Downloads. Select **a7S III 5.01**, open **Advanced & Logs**, and check **Dead/Hot-Pixel Fix** before applying a preset. The checkbox starts off. The same option includes the pixel fix in restore.

The APK is locally debug-signed. Android may refuse to install over the original app because the signing keys differ; export any wanted logs before uninstalling an original installation. No private signing key is published.

## Evidence and limitations

The APK builds successfully. Eleven Android unit tests, six Python companion tests, runtime self-tests, and simulated combined apply/restore checks passed. The finished APK signature and bundled pixel-helper hashes were checked.

This APK has **not been installed or tested on a physical Android phone or camera**. It uses Studio's upstream **44-word** A7S III pixel patch, which differs from the **39-word** Mac patch previously tested by the owner. That earlier test is not validation of this APK. Verify actual camera firmware 5.01 before using it. Experimental camera RAM patching carries risk; retain the restore route and upstream cold-reset instructions.

## Source and build

The source in this repository is based on v0.3.2-alpha with an A7S III-only backport from upstream commit `306f69d8ab398b1e31315c2b9135e5e9ac40fac4`. See LOCAL-CHANGES.txt and android/README.md. The build uses Java 21, Android SDK 35 / Build Tools 34.0.0 and Python 3.10. Run `android/gradlew -p android testDebugUnitTest assembleDebug` with those dependencies installed. Version name: `0.3.2-pixel-local`.

GPL-3.0-or-later as supplied by OpenGate Studio; individual third-party components retain their documented licenses. See LICENSE, THIRD_PARTY_NOTICES.md and [upstream documentation](UPSTREAM-README.md).
