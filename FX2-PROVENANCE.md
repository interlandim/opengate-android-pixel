# OpenGate Android — FX2 + pixel option

Adds **FX2 firmware 1.01 (experimental)** alongside the working A7S III option.

FX2: choose **FX2 (experimental) 1.01**, select PAL only if your camera uses PAL, then enable **Advanced & Logs → FX2 Pixel Fix** before Apply. Open gate and pixel fix run together. Restore Stock includes the matching pixel restore when selected. FX2 offers the 3840 × 2560 preset only.

**FX2 is offline/emulator tested only, not tested on a physical FX2.** Its pixel helpers come unchanged from [Maximapple’s unmerged FX2 PR #31](https://github.com/ArcaneLantern/fx2-open-gate-test/pull/31), commit `8fe1aa030c00d75e8167ac4782658c9c9e120da1`. This does not establish physical camera safety or successful recording. Firmware 1.01, identity, old-word and SHA guards remain in the original FX2 engine. No A7S III patch addresses are reused on FX2. No persistent-install feature is exposed.

Version `0.3.4-fx2-experimental`, code 7; same signing key as the previous custom APK. Install as an update. The previous working A7S III release remains downloadable.

Validation: original FX2 offline engine/refusal checks, combined NTSC/PAL Apply/Restore, firmware/consent/pin/cancellation refusals, Android unit tests, emulator UI Apply/Restore, and Java→Chaquopy→PMCA descriptor enumeration. No physical camera was connected during development tests.

Based on OpenGate Studio by Jeromy Kovatana, [Arcane Lantern](https://github.com/ArcaneLantern), Maximapple’s pixel work, and ma1co’s Sony-PMCA-RE. Original licenses and notices are preserved; source included. This is an independent custom build.

Download `OpenGate-Studio-FX2-Pixel.apk` below.

Vendored FX2 root: fx2_vendor/. Original upstream source: https://github.com/ArcaneLantern/fx2-open-gate-test

The Android adapter imports the original fx2_apply/one_session engines in an isolated module context. Plans are limited to check/dump, og2560 and its putback plus d16/e16 pixel steps and e17/d17 putback. No camera helper bytes are edited. Desktop platform enumeration is nonfatal; USB is routed through the existing Android USB shim. The vendor tree retains other original source for attribution and reproducibility; it is not exposed as app commands.
