# Rebuild the handheld

Run these commands from the parent of this folder. Use Node 22 or newer, Python 3.10 or newer and Zig 0.14.1. The native scorer also needs a C compiler with GNU C11 extensions, the math library, curl and Pillow. See [the scoring notes](../scorer/README.md).

```sh
sh core/build.sh wasm
(cd games && python3 Drift.py && python3 Orbit.py && python3 Bloom.py)
python3 web/build.py
node check/link.cjs
node check/stream.cjs
node check/replay.cjs
node check/storage.mjs
node check/phone.mjs 4
node check/phone.mjs 4 --audio
```

If Zig is missing, install it locally with `python3 -m pip install --target .tools ziglang==0.14.1` and use `ZIG="$PWD/.tools/ziglang/zig" sh core/build.sh wasm`. For the two browser tests set CHROMIUM to a local Chromium executable if it is not called chromium. Run the phone check on an otherwise idle computer. The argument sets the CPU slowdown.

```sh
sh run.sh
sh board.sh
python3 capture/bench.py
```

The three last commands retrieve pinned upstream tests. Offline options are described in [the runner](../scorer/README.md) and [the bench](../capture/README.md). A filtered runner invocation leaves the complete results untouched.

The editable [SameBoy 1.0.5](https://github.com/LIJI32/SameBoy/tree/v1.0.5/Core) source in Core provides the CPU, LCD, audio, timer, cartridge controllers, serial port and memory buses. Dot Pocket changes timing and bus logic there. boot.c synthesizes the handoff to cartridge address 0100, without console firmware. bridge.c connects a copy of the machine to Wasm. machine.js owns the public interface. The native runner uses the same C machine and boot path with an independent measurement adapter in scorer/probe.c. WebAssembly uses a reactor with no filesystem, host clock or entropy provider. Build flags are in build.sh. Read [the interface](../machine.md) and [licences](../THIRD-PARTY.md) before reusing the code.

For a longer signal check run `node check/phone.mjs 4 --audio --minute`. The meter compares left and right output, counts crossings with hysteresis, measures the shortest and longest cycle of a constant pulse, and flags silence after the first audible sample. The period tolerance of 20 percent, the initial six-second measurement and the optional 60 seconds are test choices. See [the results](../evidence/phone.txt). Chromium uses a headless audio device. The experiment has no microphone input and cannot assess physical speakers.

To check audio recovery, run `node check/phone.mjs 4 --stall`. Add `--minute` for a longer initial interval. The deliberate 135 ms block comes after the speed measurement. The test expects audio starvation in that block, then requires no new scheduling gaps and speed within two percent in the following 3.5 seconds. These intervals and tolerance are test choices. The rewind comparison uses the dot count immediately before rewinding.
