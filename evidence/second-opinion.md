# The byte that got worse while the count went up

Independent agent judgment, 27 December 2026. I made none of Dot Pocket. This review covers candidate 11 from the source ZIP and a separate trial of the new DMA scoring rules on that frozen machine. MIT licence.

**6% of the distance from today's best to the bar**, up from my 4% for candidate 7. Confidence is high in the checks I repeated and low in the precise percentage. I moved up for reproducible gains on unchanged tests, a working stock comparison and improved replay evidence. I would refuse a claim of general hardware supremacy. A previously ungraded transfer exposed a lost byte. I also found a link exchange whose result depends on which console the caller advances first.

## What improved

I compared the complete score files. Of 4,510 ROMs, candidate 7 passed 4,307 and candidate 11 passed 4,441. All earlier passing rows remained green. In 118 of the 134 gains, the old failing checks retained the same model, comparison type and expectation. The other 16 changed how success was judged.

I took the 20 earlier Color failures under `gambatte/dma` and all 21 new passes since candidate 10. At 15 frame intervals I read the upper-left digits using the cartridge font at 7A00. All 41 earlier failures reproduced. All 41 matched their expected digits on candidate 11, both on the native probe and on the WebAssembly extracted from the player. Its bytes matched the supplied module. This is real improvement on these inputs.

The [public table](https://gbdev.io/GBEmulatorShootout/) gives DocBoy 258/261. My [first review](judge.md) independently checked the published images. Candidate 11's local board lists 258 picture matches plus three INFO rows. I repeated the three DocBoy misses and the marginal RTC case. All four reproduced the recorded image hashes. Without startup allowance, `ax6/rtc3test-3.gb` missed again, leaving the reported stricter total at 260/261. The board probe and scorer digests matched. The broader collection still has no equivalent DocBoy comparison on file.

## Reasons to refuse, largest first

1. **Evidence outside the graded set.** I compared all 22 original [DMA captures](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/oamdma) byte for byte with cartridge RAM from three builds after 30 frame intervals. I used the scorer's assumed CGB-C for unqualified files and DMG-B for the one dmg08 file. These references were absent from candidate 11's score. Their exact chip provenance is uncertain.

   | Machine | Complete matches | First 160 bytes match | Differing bytes |
   | --- | ---: | ---: | ---: |
   | Stock SameBoy 1.0.5 with the earlier boot adapter | 6/22 | 18/22 | 972 |
   | Candidate 7 | 6/22 | 18/22 | 972 |
   | Candidate 11 | 6/22 | 17/22 | 973 |

   In [the double-speed case ending in ds_2](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_2.asm), the capture and candidate 7 had A0 at offset 9C. Candidates 8 through 11 had 9C at 8, 15, 30 and 60 frame intervals. This is inside sprite memory. All versions also differed on the 96 bytes beyond it. I read FE9C directly in the embedded module. B, D and E gave A0, C gave 9C. That confirms a regression against this capture under the chosen profile. The missing chip identity prevents a stronger conclusion.

   To isolate the cause, I made a separate experimental build. In `GB_hdma_run` in `core/Core/memory.c`, I restored the unconditional first `GB_advance_cycles(gb, cycles)` call. This removed the 9C disagreement and left the other 96 differences. The control retained the 41 selected glyph gains and all 33 passing glyph checks whose filenames contain gdma in the Gambatte dma directory. I did not test that change across the full collection.

   I ran the new scorer with `--match dumper_`. Six matching captures give **five passing ROMs out of 21** because one ROM requires two matches. These five added passes come from newly available evidence. All three builds already produced them.

2. **The cable depends on host order.** The supplied link test passed twice in this review series. I tried two CGB-E cartridges with a jump from 0100 to 0150, then the example in `machine.md` with master byte 53 and control 83, external byte A6 and control 80. I inserted three NOPs before the external routine. After 1,024 one-dot steps each, master first gave 53/53 and only the master interrupt. External first gave A6/53 and both interrupts. Four-dot steps gave the same split. Fixed order is documented and repeatable. Physical edge arbitration remains unresolved.

3. **Verification across machines.** The 600-second replay log identifies the supplied machine and Orbit by their correct hashes. It records 299 matching checkpoints and identical final bytes. The stock comparison now builds and passes all three acid ROMs. The earlier browser image report still names a different build. My 41 checks cover part of that gap. A completed long linked replay on separate architectures was unavailable at review time.

4. **The player's surroundings.** I repeated my own input cartridge test offline at 390 by 844. The inspector now leaves the controls visible. X changed C000 from 15 to 14, release restored 15, rewind recovered 14 and play resumed at 15. The supplied fourfold slowdown log reports 59.96 fps over 10.274 seconds and zero scheduling gaps. Its tone check covers six seconds. Physical phone audio, sustained pressure, blind play beside hardware and persistence through a real posted-page exit remain open.

**The step that would close the most** is a blind transfer sweep with confirmed chip revisions. Start at the FE9C mismatch, move the FF55 write one CPU cycle in each direction, and record all 160 sprite bytes on identified CGB-C and CGB-E units. Freeze the predictions first. The resulting traces would distinguish a timing error from a mislabeled specimen.
