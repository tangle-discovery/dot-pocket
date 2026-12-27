# One picture, two kinds of evidence

## Rebuild the bench

Run these from the folder with the player. The viewer bundles the same core as the player. The [v7.0 release](https://github.com/c-sp/game-boy-test-roms/releases/tag/v7.0) supplies paths and file digests. Only the reader supplies cartridges and reference images.

```sh
python3 capture/bench.py --zip game-boy-test-roms-v7.0.zip
```

For a fresh build, first follow the main build instructions for the WebAssembly module and score. The viewer builder uses the scorer's Python dependencies. Omitting the ZIP path downloads the pinned archive.

Open bench.html and drop the ZIP. A matching ROM by itself gives a live LCD picture. With the ZIP, a picture test also shows its reference and a map of the pixels that differ. Touch a pixel to read both colours. The palette mappings follow scorer/score.py. The saved verdicts come from score.json. Live replay uses the supplied ROM, model, button schedule and recorded time. It does not change those verdicts. Some tests have no completed display frame at the observation time. The Super Game Boy variants run only in the native scorer. Use a current browser with Web Crypto and raw deflate support.

## Look inside a transfer

After opening the release ZIP, search for `gdmalen13_oamdumper_ds_2` and choose **Replay check**. The LCD is blank because the game turned it off. Enter 009C or $FE9C in the jump field. You can also select any displayed byte. The live value should be A0. Choose **Open capture** and select the [matching .dump](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_2.dump). The bench requires the reference length and digest. The capture should still show A0 at 009C. Press the right arrow for the first disagreement at 00A0. Follow the arrows to inspect the other 95 differences.

The main search also accepts a source address. Try `FE9C`. Each capture names its matching file. The jump field takes a hex offset or a source address. For example, 009C, FE9C and $FE9C all select the same byte in an OAM dump. Use a dollar sign to force a source address. Opening the matching capture preserves that selection. For repeated ranges the source jump goes to the first copy. Select later banks or passes by offset. A clipped list shows at most 256 bytes at a time. The jump field covers the entire capture. Reference bytes appear only after a successful digest check.

The [dumper programs](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594/test/hwtests) supply the address ranges. Object copies start at FE00, video at 8000, the I/O block at FF00. The fexx reset and set program reads the same page three times. The first 4 KiB of work RAM start at C000 and subsequent 4 KiB banks use D000. The mapping names the read the cartridge made. An interrupted transfer might store a different value at that location.

For memory checks the chip reader uses [the snapshot layout](../core/bridge.c), the version and magic from [the machine structure](../core/Core/gb.h) and the 24-byte wrapper in [machine.js](../core/machine.js). After the 40-byte wasm32 clock block and eight-byte header the registers begin at offset 72. The cartridge header gives the RAM length. The two final LCDs occupy 184,320 bytes. Cartridge RAM ends immediately before them. The reader can inspect RAM even if the program disabled access after finishing the copy.

```sh
node capture/audit.mjs game-boy-test-roms-v7.0.zip --all --memory
node capture/audit.mjs game-boy-test-roms-v7.0.zip --all --captures=path/to/test/hwtests
```

The first command replays 913 readings in Chromium. The second takes the [Gambatte hardware tests directory](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594/test/hwtests) and checks all 32 original binaries, including arrow navigation through differences. See [the actual readings](../evidence/captures.txt). The ten Super Game Boy register checks need the native runner. Comparing a register at the recorded time does not independently prove the opcode that ended a native run.

## Challenge a picture in two builds

```sh
node capture/audit.mjs game-boy-test-roms-v7.0.zip
node capture/audit.mjs game-boy-test-roms-v7.0.zip --all --rgb
```

The first command samples one quick picture check per suite, model and verdict where the run took at most 16 million dots. This cutoff is a speed choice for the sample. The second visits every PNG check. Both require Chromium, check that the embedded rows exactly match score.json, load the supplied ZIP with networking turned off and compare the number of unequal pixels reported by each build. They also try the next-mismatch touch control when available. A zero count means every compared pixel agrees with the reference after the palette mappings.

Two frames can miss the same number of pixels in different places. Add `--rgb` to either run to check all three colour values at each of the 160 by 144 positions. This rebuilds the native probe in a temporary directory using the scorer’s Python and C prerequisites. It compares the entire native and WebAssembly LCD outputs after the Gambatte display filter, where applicable, and before masking low bits for the reference comparison. If the frames disagree it prints the first differing coordinate and both colours. The temporary frames are removed on exit.

## Read the hexadecimal digits

Many Gambatte tests draw a short answer in the upper left. To inspect one, load the verified ZIP, search for `glyphs` and open a result. The replay enlarges just the strip that counts. A question mark means the display did not exactly match any of the sixteen digits. Select a pixel to see the display colour and the expected colour side by side.

The scorer and viewer both read the font from the supplied archive. The 256 bytes at 7A00 in `gambatte/tima/tc00_late_tc01_8_dmg08_cgb04c_outFF.gbc` contain the sixteen 8 by 8 tiles. Each pixel is compared at five bits per channel. No font bytes or test graphics are embedded in this project.

```sh
node capture/audit.mjs game-boy-test-roms-v7.0.zip --glyphs --all
```

This command runs the browser’s reader on every glyph check and compares its answer to the recorded native reading. Omit `--all` for a short sample. Set `PROGRESS=1` to print progress.

The browser covers the picture comparison here. Register, cable and audio verdicts are covered by the native sweep.

## Rebuild the captures

The first film cut kept the whole console in view. On a 432 by 540 viewport the lower inspector controls fell below the picture. The revised shot uses a taller viewport, centres the inspector and cuts back to the playfield. The short-screen player was also adjusted.

Use Node 22 or newer, Chromium and ffmpeg with libx264. Set CHROMIUM if the executable has a different name. The recorder opens the local page through a debugging pipe. The shot lists are trusted input and can drive the browser. Use them only with a trusted local page.

```sh
node capture/capture.mjs capture/poster.json
node capture/capture.mjs capture/shots.json 30
node capture/capture.mjs capture/shots.json
```

The middle command samples one frame a second for a contact sheet. The final command records the complete silent film. CAPTURE_OUT can redirect output. An independent browser context plays each shot. Two animation ticks per captured frame keep the page's clock close to its usual refresh rate. This method cannot measure actual performance, so the FPS readout stays hidden. The still uses the running Orbit cartridge with tool buttons and the cartridge tray hidden.

| Time in seconds | Recorded action |
|---|---|
| 0 to 3.2 | Fire and dodge over the planet in Orbit. |
| 3.2 to 6 | Pull back, hold rewind and steer again. |
| 6 to 10.8 | In Drift, push off and steer between markers. |
| 10.8 to 14.1 | Jump over the thorns in Bloom. |
| 14.1 to 18.6 | Inspect tiles, memory and sound in Orbit, then return to the game. |

All action comes from index.html and the three original cartridges. Framing and button times in shots.json are editorial choices. The 1,200 by 630 still and 1,080 by 1,350 film dimensions follow the delivery format. The 160 by 144 LCD dimensions follow [Pan Docs](https://gbdev.io/pandocs/Rendering.html). See THIRD-PARTY.md for the core licence.

The film shows the compact inspector expanding over the pad. It was recorded on candidate 11, player SHA-256 `31994a3a5dcecf3849f8019f5b7168c9c65ed344266ce87b47362d0329557020`. The changed shot list guides the same inputs in the latest page.
