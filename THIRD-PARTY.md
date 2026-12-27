# What travels with the page

The [MIT licence](LICENSE) covers the original games, drawings, sound effects, web player, machine adapter, changes to the core, tests, scorer, writing and capture work made here. Drift, Orbit and Bloom were written for this project. Their source programs emit the entire game images. They contain no console boot ROM, commercial game data, sampled soundtrack or console header logo. A physical console that checks the logo at startup will reject these images.

The downloadable **Licences** link in the player and the bench carries the notices for embedded code. To read the same notices alongside the editable files, run `python3 -c "import base64,pathlib,sys; sys.stdout.buffer.write(base64.b64decode(pathlib.Path('core/NOTICE.b64').read_bytes()))"`. Keep the notices with copies.

| Component | Origin and terms | Use |
|---|---|---|
| SameBoy Core 1.0.5 | [Source](https://github.com/LIJI32/SameBoy/tree/v1.0.5/Core), [Expat](https://github.com/LIJI32/SameBoy/blob/v1.0.5/LICENSE) | Editable C files including upstream graphics data. We modified hardware behavior, startup and state handling. The iOS and HexFiend directories are excluded. The [open boot sources](https://github.com/LIJI32/SameBoy/tree/v1.0.5/BootROMs) also informed the handoff. |
| Zig 0.14.1 | [MIT](https://github.com/ziglang/zig/blob/0.14.1/LICENSE) | Compiler and runtime support for the Wasm reactor. |
| WASI libc | [Zig distribution](https://github.com/ziglang/zig/tree/0.14.1/lib/libc/wasi), MIT option | Runtime support including [musl](https://musl.libc.org/copyright.html) under MIT and [cloudlibc](https://github.com/WebAssembly/wasi-libc/tree/main/libc-bottom-half/cloudlibc) under BSD-2-Clause. Includes notices for [emmalloc](https://github.com/emscripten-core/emscripten/blob/4.0.3/LICENSE) under the MIT option. |

## Evidence obtained separately

The offline pages contain original measurements and identifiers. Neither page redistributes the collection, the board's test cartridges or their reference screenshots. Test programs and captures remain under their respective projects' terms. The build downloads public archives for measurement. No rights to redistribute those archives are implied.

* [Game Boy Test Roms v7.0](https://github.com/c-sp/game-boy-test-roms/tree/v7.0) provides the inventory, archive and instructions. The [project licence](https://github.com/c-sp/game-boy-test-roms/blob/v7.0/LICENSE) covers its own material. The [individual suites](https://github.com/c-sp/game-boy-test-roms/blob/v7.0/README.md) have separate terms. Some lack a redistribution licence.
* [GB Emulator Shootout](https://github.com/gbdev/GBEmulatorShootout) provides the [public results](https://gbdev.io/GBEmulatorShootout/), comparison rules and fixture list. [MIT](https://github.com/gbdev/GBEmulatorShootout/blob/main/LICENSE) for the project code. The local scorer measures the downloaded data independently.
* [Gambatte hardware tests](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594/test/hwtests) and [Scribbltests](https://github.com/Hacktix/scribbltests/tree/96dd2f14bc8cce1fd5df25427056e059a175e9f7) supply additional expected observations. Only lengths, hashes and other factual observations are stored. See [the runner](scorer/README.md) for the links to each protocol and test.
* [Pan Docs](https://gbdev.io/pandocs/), [Whichboot](https://github.com/nitro2k01/whichboot.gb), [AGE](https://github.com/c-sp/age-test-roms), [GBMicrotest](https://github.com/aappleby/GBMicrotest), [Mooneye](https://github.com/Gekkio/mooneye-test-suite), [SameSuite](https://github.com/LIJI32/SameSuite) and [Mealybug](https://github.com/mattcurrie/mealybug-tearoom-tests) inform the hardware model. [Disco's documented interface](https://disco.tangle.tools/agent-api.md) defines private storage.

## Tools used outside the page

The command-line workflow uses [Python](https://docs.python.org/3/license.html) (PSF), [Pillow](https://pillow.readthedocs.io/en/stable/about/license.html) (MIT-CMU), [curl](https://curl.se/docs/copyright.html) (curl licence), [GCC](https://gcc.gnu.org/onlinedocs/gcc/Copying.html) (GPL), [Node](https://github.com/nodejs/node/blob/main/LICENSE) (MIT and third-party notices), [Chromium](https://chromium.googlesource.com/chromium/src/+/main/LICENSE) (BSD and third-party notices) and [FFmpeg](https://ffmpeg.org/legal.html) (LGPL or GPL depending on configuration). These tools are not bundled. Film and posters show the running work.

## Power-up observations

The [Gambatte project](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196942db6bc31fd4196b911584c415594/libgambatte/src/initstate.cpp#L32-L49) reports a 64-byte hardware observation for uninitialized object palette RAM. We use the numerical measurements as facts, expressed as RGB555 memory words. The surrounding [GPL-2.0-or-later project](https://github.com/pokemon-speedrunning/gambatte-core/tree/d819bad196942db6bc31fd4196b911584c415594) code is excluded. Likewise the [DMG memory capture](https://github.com/pokemon-speedrunning/gambatte-core/blob/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/wram_dumper_dmg08.bin) informed the page polarity model. No WRAM dump is distributed.
