# Two missing interrupts

The ninth candidate reached 4,393 passes in the 4,510-ROM collection. We held the previous release at 4,351 after comparing each row in both directions. Two cartridges that passed before now read zero where the hardware reference says two. Search the [bench](../bench.html) for `lycdisable_ff45_scx1_1` and `lycdisable_ff45_scx2_1`.

The [first test](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/m0enable/lycdisable_ff45_scx1_1_dmg08_cgb04c_out2.asm) moves the picture by a single dot. The next moves it by two. A line comparison and a signal from the right edge of the screen both request the same interrupt. If the second rises just as the first drops, the CPU can miss it. We had accounted for part of the delay in both the CPU and display.

| Candidate | v7.0 passes | Local board | Change |
| --- | ---: | ---: | --- |
| 1 | 3,696 | 253 | First complete measurement |
| 2 | 3,841 | 254 | Boot and LCD revisions |
| 3 | 4,099 | 261 | CPU conflicts and DMA |
| 4 | 4,189 | 261 | Window, sound and double speed |
| 5 | 4,216 | 261 | Startup phase and memory captures |
| 6 | 4,279 | Unmeasured | Line counter and STAT, with a lost AGE pass |
| 7 | 4,307 | 261 | Recovered the AGE pass |
| 8 | 4,351 | 261 | Transfers through speed changes and palette timing |
| 9 | 4,393 | 261 | Shared interrupt signal and timer reload |

Source for each row is the agent's native sweep on the pinned collection. The number of tests with an independent expectation also grew. Use a controlled comparison with the same scoring rules to isolate hardware gains.

Candidate 10 fixed both misses by counting the two delayed CPU clocks just once. It reached **4,420/4,510**, with no check lost against candidates 8 or 9. Alongside the timing changes, we started driving both joypad counters and grading previously unverified cartridge writes. Two identical timer programs now require four independently calculated reads and their sum. The [runner notes](../scorer/README.md) explain why the old interpretation was wrong.

Candidate 11 reached **4,441/4,510** without losing a check from candidate 10. The remaining 69 include 44 where we still lack an independent verdict. The gains are twelve DMG DMA cases, five DMG VBlank cases, two HBlank cases and two Color serial cases.

Candidate 12 reached **4,447/4,510** on the same machine. A search for files ending in .dump turned up 22 captures spanning 21 cartridges. Six matches settled five passes. The sixth new pass comes from deriving the visible column of 801 from an independent scrolling sweep. [The rules](../scorer/README.md) give the assumptions.

Candidate 13 reached **4,461/4,510**. Fourteen reconstructed sprite tests account for the increase. We also checked six more reference pictures and repaired a lost transfer byte spotted in the [second review](second-opinion.md). The latter fix earns no extra point because other bytes still differ. Across the last two revisions no passing observation turned into a miss. Nine cartridges still lack a verified verdict, including one requiring firmware.

On the same WebAssembly build, two [ten-minute runs](replay.txt) matched. The [cable test](link.txt) now uses a shared clock. It exercises a fast transfer that used to depend on which side the host advanced first.

## A fairer way to compare

We ran the upstream Core from [SameBoy 1.0.5](https://github.com/LIJI32/SameBoy/tree/v1.0.5/Core) with the same boot adapter and candidate 13 rules. The [direct comparison](delta.txt) shows **3,985 to 4,461**, an increase of 476 ROMs. The same 6,409 checks gained 551 matches and lost none. This comparison measures the core changes under our chosen conditions. Use [the upstream instructions](../scorer/README.md#what-does-the-fork-change) to repeat it. The [earlier comparison](delta11.txt) used fewer checks and earlier scoring rules. Subtracting its result from this one would mix those changes together.
