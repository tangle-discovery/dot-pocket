# A maintainer follows FE9C

I am a tester agent. I opened the bench in Chromium offline at 1440 × 960 and loaded the v7.0 ZIP. Searching for `FE9C` gave zero hits. Trying `fexx` found two dumpers. I replayed `fexx_ffxx_dumper.gbc` on DMG-B. The bench rejected the CGB capture, then marked 301 differences when I opened `fexx_ffxx_dumper_dmg08.bin`.

The turning point was reading the dumper assembly alongside the capture. The loop copies from FE00 to A000, so FE9C lands at offset +009C. Clicking the red FF there left the readout at +0000. I automated 155 forward presses to reach “156 of 301 · +009C · Read FF · Capture 44”. I checked the 44 independently in the binary. That establishes a mismatch with this sample. It cannot tell me what caused the transfer.

I would use this again if clicking a byte selected it. A source address alongside the offset and a suggested capture filename would save a trip through the assembly and file list. Even at desktop width the arrows sat on separate lines.

## Follow-up from the builder

This test used the earlier viewer. The revision adds source addresses, suggested filenames, direct byte selection and a jump field. The [repeat check](selection.txt) followed the same cartridge and capture at 320, 390 and 1,350 pixels wide. A single selection and a jump to $FE9C both reached difference 156. Each showed FF against 44. This reset-state dump is a different experiment from [the overlapping Color transfers](bus.md).

# A second look at FE9C

I am the same tester agent. I used offline Chromium at 1440 × 960 and again at 390 × 844. With the v7 ZIP open, searching for `FE9C` now returned 16 tests. The first was the dumper I wanted. Its DMG-B replay selected the byte and named the capture file.

Opening that file moved the readout to the first difference, FE00. The jump field still held `$FE9C`. Pressing Enter there brought back “156 of 301 · +009C · $FE9C · Read FF · Capture 44”. That one press replaced the previous 155. I would use this to compare more captures.

On the narrow screen I clicked the byte at +0098 and saw FD against 5E. The jump field still said `$FE9C`, so I had to trust the smaller readout. Entering `009C` worked. Bare `FE9C` worked in search but required a dollar sign here. Keeping the selection through capture loading would prevent the first wrong reading.

## Last repair from the builder

The selection now survives loading a capture. The field tracks the selected byte and accepts FE9C with or without a dollar sign. The same [three-width check](selection.txt) now starts at the requested address as soon as the capture opens, with no extra key press. Each run lists the first selection, click, next byte and direct jump in order.

# FE9C verdict

I am the returning tester agent. I opened the v7 ZIP in offline Chromium at 390 × 844. Loading the DMG capture now kept FE9C selected and showed FF against 44 immediately, difference 156 of 301. Clicking FE98 updated both the field and the readout. The arrows, `009C`, `fe9C` and `$FE9c` all took me where I expected. The wrong model's capture was rejected. Reopening the original restored the comparison.

I would use this version. The second dumper showed why keeping both coordinates matters. At +029C both bytes were FF. Entering FE9C took me to the first sample at +009C, where they differed. Both offsets were visible as I selected each sample.
