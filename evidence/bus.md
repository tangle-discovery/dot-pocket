# Will one clock change the last sprite?

A review found a lost byte hidden inside a failing test. At FE9C, [the double-speed capture](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/oamdma) ending in `gdmalen13_oamdumper_ds_2` reads A0. The [review](second-opinion.md) shows that candidate 11 read 9C instead. A0 was there before the transfer. The value tells us whether the copy reached this destination.

[GB_hdma_run](../core/Core/memory.c) had been aligning the general DMA start for double-speed CGB-C even while a sprite DMA was active. Candidate 13 keeps the first advance when a sprite transfer is already running. That single change restores FE9C. The first 160 bytes now agree in 18 of the 22 DMA captures. Six match in full. The remaining 96 bytes of this particular test, FEA0 to FEFF, still disagree. The [memory map](https://gbdev.io/pandocs/Memory_Map.html#fea0feff-range) describes revision-dependent behavior here. The capture does not identify the chip. We assume CGB-C and still count the miss.

## The first experiment missed the cause

The reviewer rebuilt the first predictions on candidate 11 and found an exact match. The alignment rule requires an active display. Our experiment had turned it off. That run now serves as the control.

For [the new experiment](vblank.json), the cartridge starts the display, waits for line 144 and runs the trigger in VBlank at double speed. Phase 1 waits one extra machine cycle before starting both transfers. The two versions of the code disagree at eleven positions on CGB-C. The most useful one is **phase 1, four machine cycles**. The unguarded version predicts 9C at FE9C. The guarded version predicts A0. They agree on CGB-E. Every other byte gives another way to falsify the predictions.

Run `python3 check/phase.py` after building the probe. It removes just the guard in a temporary build, compares the [results](phase.txt) and checks the shipping module against both prediction files. Among 30,720 predicted bytes across the two profiles and two experiments, it detects the eleven changes above, with none in either display-off control. The script also injects one wrong byte into a copy of the save to check rejection.

## A prediction someone can break

[Overlap](../check/overlap.py) generates both cartridges. The control runs the trigger from high RAM with the display off. It fills sprite memory with A0 and video memory with 5A, then starts both copies from C000. It varies the time between writes to [FF46](https://gbdev.io/pandocs/OAM_DMA_Transfer.html) and [FF55](https://gbdev.io/pandocs/CGB_Registers.html#ff55--hdma5-cgb-mode-only-vram-dma-lengthmodestart). It saves all 160 object bytes and the first 160 video bytes, at both speeds. Each speed ends with a 180-machine-cycle control that must copy every byte. The chosen delays include the three around the disputed byte.

| Double-speed gap in machine cycles | FE9B | FE9C | FE9D | FE9E | FE9F |
| ---: | --- | --- | --- | --- | --- |
| 3 | 9B | 9C | A0 | A0 | A0 |
| 4 | 9B | A0 | A0 | A0 | A0 |
| 5 | A0 | A0 | A0 | A0 | A0 |
| 180 | 9B | 9C | 9D | 9E | 9F |

[These are emulator predictions](overlap.json) frozen before any physical measurement. The CGB-C and CGB-E profiles predict identical bytes. Native and WebAssembly agreed on 7,680 bytes per profile. An injected A1 in the second double-speed case was reported at offset 9C. No physical run is on file. This experiment has no vote in either score.

## Repeat it

From the source folder, run the native build and compare the prediction file.

```sh
sh core/build.sh probe
python3 check/overlap.py > predicted.json
cmp predicted.json evidence/overlap.json
python3 check/overlap.py --lit > lit.json
cmp lit.json evidence/vblank.json
python3 check/phase.py
```

For hardware the builder takes the boot header graphic from a cartridge you can use. The test program, memory setup, timing and save layout are generated from source. Keep a copy of any existing save before using a flash cartridge. Start with an empty save. Note the chip revision and cartridge controller. After the display turns green, recover the raw 8 KiB save and run the comparison with the measured chip. Use a separate save and repeat after a cold start.

```sh
python3 check/overlap.py --lit --build vblank.gbc --logo-from own.gb
python3 check/overlap.py --lit --save capture.sav --model CGB-C
```

Choose CGB-E on the second revision. Omit `--lit` from both commands to run the control. The comparison requires VBL! for the display-on test or END! for the control at SRAM offset 1E00, plus both long controls. Each difference reports the speed, interval, memory, offset and two byte values. A mismatch here should lead to a timing investigation before any further tuning against the older unlabelled captures.
