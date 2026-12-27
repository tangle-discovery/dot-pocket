# Why 258 on the Game Boy table means 255 green pictures

Initial research by a field agent, checked 26 December 2026. The final [methods](../scorer/README.md) and [comparison](../shootout.md) describe later decisions. The [original project](https://github.com/daid/GBEmulatorShootout) points to [gbdev](https://github.com/gbdev/GBEmulatorShootout). Its [published table](https://gbdev.io/GBEmulatorShootout/) was updated 23 December 2026 at 02:42:34 UTC. **DocBoy leads at 258/261.** The first change to our plan came from reading the [counting code](https://github.com/gbdev/GBEmulatorShootout/blob/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/build.py#L23). It includes three informational results in the numerator. These have no expected picture. They are both versions of `acid/which.gb` and `daid/rom_and_ram.gb`. Three SGB rows have no DocBoy result.

| Emulator | Published | PASS on identical DMG and CGB rows with a reference | PASS on the subset with identical v7.0 ROM bytes |
|---|---:|---:|---:|
| DocBoy | 258/261 | 255/258 | 52/53 |
| SameBoy | 255/264 | 249/258 | 44/53 |
| Emulicious | 254/261 | 251/258 | 46/53 |

I extracted the first three columns of results in the HTML, retaining empty cells. I joined the [test definitions](https://github.com/gbdev/GBEmulatorShootout/tree/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/testroms) by full case name. There are 165 DMG and 93 CGB scored rows, covering 255 distinct ROM byte sequences. Matching each SHA-256 to the [v7.0 ZIP](https://github.com/c-sp/game-boy-test-roms/releases/tag/v7.0) left 25 Blargg, 24 Mealybug, three acid and one other match. Names alone would have joined different builds. Keep separate runs. Reproduction notes and the extracted rows are in `scratch/field/compare.py` and `scratch/field/board.json` during development.

The [board comparator](https://github.com/gbdev/GBEmulatorShootout/blob/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/util.py#L171-L178) compares Pillow greyscale levels, accepting an absolute difference up to 50 at every pixel. One clear reason to preserve each source's own rule is `cgb-acid2.gbc`. For identical ROM bytes, comparing the two published reference PNGs with Pillow gave maximum channel differences of 20 red, 64 green, 0 blue, and 38 in greyscale. The board accepts this pair. Exact RGB comparison distinguishes them.

## Five references to work beside

1. [DocBoy](https://github.com/Docheinstein/docboy) ([MIT](https://github.com/Docheinstein/docboy/blob/master/LICENSE)) models instruction machine cycles, a pixel FIFO at dot resolution, distinct memory buses and serial bits. Its three board misses are `acid/cgb-acid-hell.gbc`, `samesuite/apu/channel_1/channel_1_sweep_restart_2.gb` and `cpp/latch-rtc-test.gb`.
2. [SameBoy](https://github.com/LIJI32/SameBoy) ([Expat for the core](https://github.com/LIJI32/SameBoy/blob/master/LICENSE)) passes those three, and provides a portable C core with model selection and open boot replacements. Its nine board misses all occur during DMG Mealybug mode 3. Inspect [CPU write conflicts](https://github.com/LIJI32/SameBoy/blob/v1.0.5/Core/sm83_cpu.c) and [pixel fetches](https://github.com/LIJI32/SameBoy/blob/v1.0.5/Core/display.c) together.
3. [DMG acid2](https://github.com/mattcurrie/dmg-acid2) turns mistakes in priority, clipping and tile selection into a visibly broken face. Start here. Passing it alone leaves mid-scanline timing open.
4. [Mealybug Tearoom](https://github.com/mattcurrie/mealybug-tearoom-tests) changes registers during drawing. The repository distinguishes expected emulator pictures from photos of physical screens. Compare each line for the intended chip revision. Watch `m3_scy_change.gb` for which tile row each plane sees.
5. [Mooneye](https://github.com/Gekkio/mooneye-test-suite#passfail-reporting) checks an instruction boundary and the six registers B, C, D, E, H, L. The pass values are 3, 5, 8, 13, 21, 34. The same guest sends them on the serial port, useful as a second independent observation.

## What can decide a pass

The [collection guide](https://github.com/c-sp/game-boy-test-roms/tree/v7.0/src/howto) defines different exit conditions. I counted 1,086 .gb and 3,424 .gbc files across 18 suites in the downloaded ZIP. There are 541 PNGs at 160 by 144 and one differently sized Bully logo. The collection's MIT licence covers its own work. Individual test licences vary. Obtain the archive for verification and keep the ROMs out of the player.

- [Gambatte](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196/test/testrunner.cpp#L241-L276) uses only the top five bits of each RGB byte. Read the hex tiles at the top left, or compare the whole picture when provided. For audio, test whether the last frame's stereo samples are constant. In 3,524 ROMs, 3,210 have an `_out` name, 219 have model PNGs and 95 have neither. Run every one. Record missing evidence as unverified.
- [GBMicrotest](https://github.com/c-sp/game-boy-test-roms/blob/v7.0/src/howto/gbmicrotest.md) checks the byte at FF82 for 01. Comparing FF80 to FF81 can give a false pass. Give `is_if_set_during_ime0.gb` at least 380 ms.
- [Blargg](https://github.com/c-sp/game-boy-test-roms/blob/v7.0/src/howto/blargg.md) documents a disagreement between the terminating screenshots from SameBoy and repeating runs of `cgb_sound` on CGB-E and `dmg_sound` on DMG-C hardware. On CGB-B, case 3 also fails with 04. Report the reference match separately from the hardware claim. Run `interrupt_time` on CGB.
- [Pan Docs](https://github.com/gbdev/pandocs/blob/master/src/Rendering.md) defines a fixed 4,194,304 dots per second through double-speed transitions. A frame takes 154 × 456 = 70,224 dots. Drive audio, clock and controls by emulated time. Keep inspector reads out of the bus access trace.
- [Private saves](https://disco.tangle.tools/agent-api.md) use `disco.mine.get` on open and `disco.mine.set` after interaction. The page and reader share a 32 MB allowance. Standalone and draft storage lasts until closure. Attach each save to its cartridge identity.

## Tools checked

| Tool | Licence | Command run |
|---|---|---|
| curl 8.22.0 | [curl](https://curl.se/docs/copyright.html) | `curl --version` |
| Python 3.12.14 | [PSF](https://docs.python.org/3/license.html) | `python compare.py` |
| Pillow 12.3.0 | [MIT-CMU](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | `python -m PIL` |
| GCC 14.2.0 | [GPLv3](https://github.com/gcc-mirror/gcc/blob/master/COPYING3) | `gcc -dumpfullversion` |
| Zig 0.14.1 | [MIT](https://github.com/ziglang/zig/blob/0.14.1/LICENSE) | `zig version` |
| Node 22.24.0 | [MIT with bundled dependencies](https://github.com/nodejs/node/blob/v22.x/LICENSE) | `node -v` |
| Chromium 156.0.8078.47 | [BSD with bundled dependencies](https://github.com/chromium/chromium/blob/main/LICENSE) | `chromium --version` |
