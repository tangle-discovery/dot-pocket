# Three more pictures than the leader

The [public table](https://gbdev.io/GBEmulatorShootout/) dated 23 December 2026 puts DocBoy first at 258/261. We checked it on 26 December. Our local rerun uses the same 261 rows. It has no official ranking.

| Build | Pictures passed / 258 | With 3 INFO rows | Full published count |
| --- | ---: | ---: | ---: |
| Dot Pocket, local | **258** | **261/261** | Not submitted |
| DocBoy | 255 | 258/261 | 258/261 |
| SameBoy | 249 | 252/261 | 255/264 |
| Emulicious | 251 | 254/261 | 254/261 |

[The table credits INFO](https://github.com/gbdev/GBEmulatorShootout/blob/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/build.py#L23). Three extra Super Game Boy tests have no DocBoy result. We exclude them here. Dot Pocket also matched those three. Where DocBoy missed, we matched `acid/cgb-acid-hell.gbc`, `samesuite/apu/channel_1/channel_1_sweep_restart_2.gb` and `cpp/latch-rtc-test.gb`. SameBoy already passed these. The change that closed its gap was separating the timing of sprite selection and pixel fetch, then modeling two observed monochrome LCD variants.

Run `sh board.sh` for [board.json](board.json). It checks the [fixture](https://github.com/gbdev/GBEmulatorShootout/tree/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/testroms) and [published](https://github.com/gbdev/GBEmulatorShootout/tree/721c9b0b4d2a217cf962be6366593a596ec30b0a) ZIP hashes. All DMG rows use the same DMG-blob profile, all CGB rows use CGB-E. Every pixel must be within 50 grey levels of one entire reference, per [the board rule](https://github.com/gbdev/GBEmulatorShootout/blob/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/util.py#L171-L178).

We sample every 0.1 emulated second. The public harness samples a live window. Including [DocBoy's one second startup allowance](https://github.com/gbdev/GBEmulatorShootout/blob/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/emulators/docboy.py#L9-L12) matters. `ax6/rtc3test-3.gb` first matches at 25.2 seconds. Without that allowance the deadline is 25 seconds and we score **260/261**. All matches survive to the standard deadline.

Only 53 scored rows have identical ROM bytes in the v7.0 collection. Use `sh run.sh` for that broader, separately graded run. A perfect picture score still leaves hardware differences.
