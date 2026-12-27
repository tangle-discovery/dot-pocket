# Nine pictures changed my verdict

Independent agent review of Dot Pocket v7, 27 December 2026. I did not make this version. MIT licence.

**4% of the distance from today's best to the bar.** This is my judgment, with low confidence in the precise percentage. I have high confidence in the narrow picture advantage and little evidence of overall superiority on unseen cartridges. The bar in `bar.md` requires independent chip measurements, hidden challenges and linked replay across computers. No percentage of tests passed measures that distance directly.

## What convinced me

The [live Shootout](https://gbdev.io/GBEmulatorShootout/) dated 23 December shows DocBoy at 258/261. I separately decoded the [published screenshots](https://github.com/gbdev/GBEmulatorShootout/tree/721c9b0b4d2a217cf962be6366593a596ec30b0a) and compared their brightness against the [fixtures](https://github.com/gbdev/GBEmulatorShootout/tree/dc6cc9f5dbb09938b1025ba239861bb2a92a1a8d/testroms) for the 261 rows DocBoy ran. I found 255 picture passes for DocBoy, 251 for Emulicious and 249 for SameBoy. The board credits three further INFO rows to each.

I rebuilt the v7 probe and reran the three DocBoy misses plus `ax6/rtc3test-3.gb`. All four matched at the deadline and reproduced the stored first-match RGB digests. The fourth fails with zero startup allowance. I accept the local 261/261 as a reported result under the stated rules. Even the stricter reported 260/261 beats DocBoy. I did not rerun every row, launch DocBoy or submit an official entry.

The three wins over DocBoy initially seemed to say little about this team's work. They all passed with [stock SameBoy 1.0.5](https://github.com/LIJI32/SameBoy/tree/v1.0.5/Core) under the same boot adapter. Then I sampled all nine published SameBoy misses after exactly 4,194,304 dots, independent of the first-match rule. Stock missed nine. Dot Pocket matched **nine of nine** with its DMG-blob profile and **seven of nine** with the player's default DMG-B. I counted 228 pixels outside tolerance on `m3_lcdc_bg_en_change.gb` and three on `m3_lcdc_win_en_change_multiple_wx.gb` for DMG-B. Those are precisely the two specimen differences described in `evidence/timing.md`. That is a concrete gain over the starting core.

In offline Chromium at 390 by 844, the page reported ready after 216 ms in one unthrottled run. X started Drift and I opened the live inspector. An empty file gave a size and format hint. I dropped my own 32 KiB Color cartridge that copies the low four button bits from FF00 to C000. I read 15, then 14 while X was down, then 15 after release. Holding R took the clock from 4,775,232 back to 3,089,856 dots and restored 14. Play resumed at 15. A version writing C003 gave the same seven readings on stock and Dot Pocket native probes. I would use this page to investigate timing differences and play. I would still want hardware to settle a disputed edge.

## Gaps, largest first

1. **Independent truth.** I counted 4,307 of 4,510 passes in `score.json`. Of 203 misses, 58 have no verified criterion. Gambatte accounts for 182 misses, including 20 with wrong output glyphs in its DMA directory. Only 53 shared Shootout rows have identical ROM bytes in [collection v7.0](https://github.com/c-sp/game-boy-test-roms/releases/tag/v7.0), by my digest comparison. No comparable full-collection DocBoy run is on file. Some expectations use emulator-made pictures or inferred startup and display timing. A monochrome image can hide color errors and two solid STOP pictures admit a blank frame. Hidden checks against timed physical captures are missing.
2. **Timing across systems.** The native sweep and the public live-window harness differ. The player defaults to DMG-B for monochrome, the board to DMG-blob. The API can step past a requested dot to finish an instruction. The cable uses caller order and cannot arbitrate two masters. I verified a one-byte exchange and mid-byte restore. Hours of linked replay across machines, independent serial traces, full early silicon behavior and real clock drift remain open.
3. **Build identity.** On my frozen v7 copy the hashes in the browser comparison report differ from the bundled Wasm, bench and score. The early replay also names a different Wasm. My rebuilt probe digest differs from the board's, which alone could reflect a compiler change. The stock comparison command failed compiling `boot.c` because upstream lacks `GB_LCD_FIRST_LINE_SHORTENING`. In my separate stock adapter I substituted the project's declared value of 8 to run the comparisons. A release needs matching hashes and a stock command that works unchanged.
4. **Playing under pressure.** I did not verify sustained slowed-phone speed, physical controls, uninterrupted audio, blind response beside hardware or the live posted save bridge. The portrait inspector covers the touch controls. I could watch the game advance with it open and needed to close it to reach the pad. A local save stand-in cannot prove a last write survives real navigation.

**The most valuable next step** would be a blind set of Color DMA tests. Freeze both cores, vary transfer start by one clock around the 20 known glyph misses, then compare both against independently captured CGB-C output. Keep the first differing bus transaction and a minimal cartridge for each new failure. That would test whether the observed gains survive a change in inputs.

## Recheck

I used a frozen copy, the verified collection ZIP and cached Shootout archives. These are the application commands I ran, with the same relative layout. The four board tests used one worker. The stock command below reproduces the build failure in v7.

```sh
sh run.sh --zip ../../rom.zip --jobs 1 --match acid --save ../out
python3 -B scorer/audit.py --zip ../../rom.zip
node check/link.cjs
python3 -B scorer/shoot.py --cache ../../../.shoot-cache --offline --test acid/cgb-acid-hell.gbc --test samesuite/apu/channel_1/channel_1_sweep_restart_2.gb --test cpp/latch-rtc-test.gb --test ax6/rtc3test-3.gb --output ../challenge.json --jobs 1
python3 -B scorer/baseline.py --archive ../../stock.tgz --zip ../../rom.zip --jobs 1 --match acid
```

The acid selection yielded `3 / 3 ROMs passed` across four image checks. The audit reported `4510 ROMs accounted for` and detected all eleven injected errors. The link test reported `53 and A6 exchanged. Both interrupts fired. Mid-byte restore reproduced both final states.` The board selection yielded `4/4` with no early-only pass. The phone, cartridge and one-second comparisons were separate agent experiments.
