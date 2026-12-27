# A perfect board and 49 misses

[Play Dot Pocket](../index.html) or [open the test bench](../bench.html). The player is a single 550,618-byte file. Tap the skier, steer between flags and hold rewind to take another line. All three cartridge programs are [original and editable](../games/). The folder button opens a file on your device.

## What the scores mean

| Question | Result | How to repeat |
| --- | --- | --- |
| Did it match every picture on the leader's board? | 258/258, plus 3 informational rows | [sh board.sh](../shootout.md) |
| Did it pass every cartridge in the larger set? | 4,461/4,510 across 18 suites | [sh run.sh](../scorer/README.md) |
| Did editing the upstream core help? | 476 more passes with the same grader, no passing check lost | [Compare both cores](delta.txt) |
| Is there a record of every miss? | [40 observed failures and 9 unverified](remaining.md) | [Search all 4,510 rows](../score.json) |

The [public leader](https://gbdev.io/GBEmulatorShootout/) was DocBoy at **258/261** on the table dated 23 December 2026. Dot Pocket's **261/261** is a local comparison. Only [53 rows](final-review.md) also have identical cartridge bytes in the larger set. We used the same one-second startup allowance as the leader. Without it the late RTC picture costs a point. The public comparison is about grayscale frames. It cannot establish the world's most accurate sound, colour or link timing.

The [clean build](clean.txt) reproduced both score files. [Browser replays](browser.txt) agreed with native observations on 516 pictures, 4,686 digit strips and 913 register or memory readings. For a quick check, run `python3 check/recount.py` without downloading anything. We kept the first complete board build in the separate archive `versions/261/` even as the [next eight revisions](changes.md) improved on its 4,216 passes. The downloadable source omits the historical folder, test ROMs and media. The comparison runs use external pinned fixtures. The player and bench work offline.

## Why the last point can mislead

An independent agent found a worse result hiding inside a better total. The last sprite had a byte written when a [hardware capture](bus.md) said it should keep its old value. Fixing it changed zero verdicts. Ninety-six later bytes still differ. The latest 20 additional passes came from better reference coverage, including fourteen [derived sprite checks](../scorer/README.md#fourteen-unlabelled-gambatte-sprite-cartridges). If those fourteen are set aside as unverified, the total is 4,447. The [PNG inventory](pictures.json) accounts for every archived image, even those with inactive tags or for another system.

To see that byte, load the v7.0 ZIP on the bench and search for `gdmalen13_oamdumper_ds_2`. Look just before offset 00A0. [Open the capture](../capture/README.md#look-inside-a-transfer) to compare all the bytes.

## What still needs a real device

The [independent agent](final-review.md) judged **8% of the way from today's best to the century standard**, with high confidence in the individual gains and low confidence in that percentage. The [standard](../bar.md) calls for physical evidence behind every observation. Here are the largest gaps in order.

1. **Known chips.** The most valuable next test is to run the [frozen transfer cartridge](bus.md) on identified CGB-C and CGB-E units across cold starts. The two timing rules disagree on just eleven bytes. A full DocBoy comparison on all 4,510 cartridges is also missing.
2. **Link edges.** The [paired clock](../machine.md) exchanged [4,096 bytes each way](link.txt) and resumed in fresh machines. The receiver runs first. Arbitration between two masters, physical sub-instruction timing and hours of linked play across different computers remain unproven. The [ten-minute single-game replay](replay.txt) matched every final byte. For [two emulated hours](hours.txt), Node and Chromium on the same computer agreed across 3,584 checkpoints and on the final state digest. The runs supplied 25,609 input changes each.
3. **Hands, speakers and persistence.** An [agent on a phone layout](handheld.md) lost the controls behind the inspector. It now docks over the game shelf. Another [agent](player.md) needed time to reposition after a save. Restores and rotations now wait for input. [Chromium at fourfold CPU slowdown](phone.txt) measured full speed in a 390 by 844 window. This checks emulated touch, a simulated gamepad and the sound signal. Physical phone heat, controller latency and speaker quality are still open. A [stand-in for private storage](storage-integration.txt) passed reload, battery, settings, Continue card and three-slot checks. A live post must still prove persistence, especially when the reader leaves before an asynchronous write finishes.

## A gap the short run missed

The initial ten-second phone check reported no audio scheduling gaps. The [minute-long gameplay run](phone.txt) averaged 59.75 fps and flagged one gap. A separate minute of a held pulse had zero measured gaps. Increasing the queue from 68 to 94 ms added delay and still left two gaps in a game trial. The host workload varied, so those numbers cannot rank the two queues reliably. The release keeps the shorter initial delay. Audio during a browser stall can still break up.

In a separate recovery check the tester deliberately blocked the main thread for 135 ms. It detected one gap, then no additional gaps during 3.5 seconds of monitored recovery. Run `node check/phone.mjs 4 --stall` to repeat it.
