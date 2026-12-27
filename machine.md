# One clock, two consoles

Run `node check/link.cjs` in the extracted folder. Two 32 KiB cartridges made in memory exchange 53 and A6 hex through the emulated serial registers. The program checks both interrupts, loads a save from the middle of that byte and compares every byte of both resulting states.

Here is a complete version for Node. Run it from the same folder.

```js
const fs = require('node:fs')
const Pocket = require('./core/machine.js')
const create = Pocket.compile(fs.readFileSync('core/machine.wasm'))
function cart(data, clock) {
  const rom = new Uint8Array(32768)
  rom.set([0x3e, data, 0xe0, 1, 0x3e, 0x80 | clock, 0xe0, 2, 0x18, 0xfe], 0x100)
  return create(rom)
}
const a = cart(0x53, 1), b = cart(0xa6, 0)
const pair = Pocket.cable(a, b)
pair.step(1800)
const mid = pair.state()
pair.step(4000)
pair.load(mid).step(4000)
console.log(a.read(0xff01).toString(16), b.read(0xff01).toString(16))
// a6 53
```

In the player, `window.pocket.create(rom, model)` uses the already compiled module. Each instance gets its own memory. Use a Uint8Array or ArrayBuffer, up to 8 MiB. The optional model defaults to CGB-E if header bit 7 at 0143 is set, DMG-B otherwise. See `Pocket.models` for presets. DMG-0 changes startup only. DMG-blob selects an alternate LCD profile measured by the Mealybug suite.

## A fast cable needs one caller

A tester agent started a fast Color exchange with the receiving cartridge three NOPs behind. Stepping the clock first let it send a bit before the other CPU had armed its port. The master read 53 instead of A6. Swapping the order restored A6. That changed the example above.

Use `Pocket.cable(clock, external)` for two machines on the same dot. Press buttons on each machine, then call `pair.step(n)`. It advances the receiver first and clock source second, one dot at a time. This fixes the caller order even when a step ends in the middle of a bit. `pair.state()` returns two snapshots. `pair.load(states)` restores the pair, rolling back both on an error. Use `pair.disconnect()` to return to separate play. Treat this stepper as a serial test interface. The final one-dot call exposes at most one audio pair, so it does not stream the earlier audio for playback.

`node check/stream.cjs` exercises that three-NOP boundary. A second pair sends different counters through both ends for 4,096 bytes. It compares all 8,192 received bytes and loads a paired snapshot into two new machines. This is a scheduling convention for simultaneous instructions. A physical trace of the three-NOP case is not on file.

## Feed the same inputs

* `press(buttons)` replaces the complete set of held buttons. Use `['right', 'a']`, a single string or mask 17. Bits 0 through 7 are Right, Left, Up, Down, A, B, Select, Start. Release with `press(0)`.
* `step(cycles)` advances by nonnegative integer LCD dots. The [clock](https://gbdev.io/pandocs/Rendering.html) runs at 4,194,304 dots per second even at double CPU speed. A normal frame takes 70,224 dots. The CPU finishes the instruction spanning the deadline. The next call pays back any excess in half dots. Observations can therefore be ahead of the requested time by part of an instruction. `cycles` counts the requested time. Pin input events to that clock.
* `state()` returns a fresh Uint8Array with clock debt, private RAM, cartridge RAM, both screen planes, held buttons, serial latches, sound filter state, RTC and random state. `load(state)` resumes it. Both consoles need the same cartridge, module build and model. Use trusted snapshots. The header checks accidental damage, size and cartridge identity. It provides no authentication. Game files, cable connections, host audio buffers, rewind history and inspector traces stay outside the snapshot.
* `linkOut()` samples the outgoing data bit. `linkIn(bit)` clocks one bit into a port set for external clock. For a hand-driven cable, sample both ends before advancing either. For a console generating its own clock use `connect(peer)` as above. At each internal edge the adapter samples the peer and shifts the outgoing bit into it. Disconnect with `connect(null)`. A disconnected input reads high. Keep step size and order fixed across machines and restore the pair together. The scheduler does not arbitrate two masters or resolve edges inside another CPU's instruction.
* `battery()` returns a copy or null. `loadBattery(bytes)` restores it on cold boot. Plain SRAM is raw. Clock cartridges include emulated clock state. Time advances with the console, including during replay. Time spent away adds nothing.
* `screen` is live 160 by 144 RGBA, top left first. `audio` exposes signed interleaved 48 kHz stereo from the latest step, capped at 4,096 pairs per internal batch. Copy before stepping again. Step one frame or less to stream audio. `read(address)` peeks at the memory bus. `trace(true)` enables an optional 256-page read and write map in `hits` and a ring of 2,048 four-channel amplitude samples in `channels`. `cursor` indexes the next sample. `vram` holds one or two 8 KiB banks.

## Challenge the clock

`node check/replay.cjs` drives Orbit twice for 600 emulated seconds. In the second run the caller divides the same dot budgets differently and reloads into fresh instances at minute boundaries. The test checks intermediate state digests, final bytes and rejection of a damaged save. The [serial registers](https://gbdev.io/pandocs/Serial_Data_Transfer_(Link_Cable).html) can be exercised without a game using the example above. These are repeatable checks. They leave open a many-hour test of two linked machines on different architectures.

To compare two hosts over a longer interval, run `node check/replay.cjs --hours straight` on one and `node check/replay.cjs --hours split` on the other. Each takes the same Orbit cartridge through 7,200 emulated seconds. The first line identifies the game and machine. The second includes SHA-256 of the concatenated lowercase hexadecimal checkpoint digests and a separate final state digest. Compare both lines exactly. Unlike the short check this can run separately on each device, so the clocks never need to agree. The cable is tested separately.


In Chromium use `node check/host.mjs` instead of the straight Node pass. The program opens index.html offline, checks that it contains the exact same cartridge and Wasm, then advances the player's own constructor in the browser. Compare its two output lines with `node check/replay.cjs --hours split`. Browser status goes to standard error. The optional `--short` mode drives only 600 emulated seconds.

The [two-hour run](evidence/hours.txt) matched in Node and Chromium on one computer. Repeat the two commands on different hardware to test the remaining portability question. Both hosts used the same game and module hashes.
