"""Machine-cycle and pixel-clock observations from Mooneye's logic captures.

Run this module to recheck the constants against the three source VCD files.
The scorer itself needs no extra download.
"""
from hashlib import sha256
from subprocess import check_output

TARGETS = (0x3fff, 0x7fff, 0x9fff, 0xbfff, 0xdfff, 0xfdff, 0xfe9f, 0xfeff,
           0xff00, 0xff01, 0xff04, 0xff0f, 0xff1f, 0xff2f, 0xff3f, 0xff4f,
           0xff5f, 0xff6f, 0xff7f, 0xfffe, 0xffff)

# Clock indices after HBlank wakes HALT. Exclude idle cycles with no
# transfer. A vector read, two stack pushes and two pops are visible.
HBLANK = {0: 0x01ac, 3: 0xfffd, 4: 0xfffc, 5: 0x0048, 6: 0xfffc, 7: 0xfffd,
          9: 0x01ac, 10: 0x01ad, 11: 0x01ae, 12: 0x01af, 13: 0x01b0,
          14: 0xff41, 15: 0x01b1, 16: 0x01b2, 18: 0x01a5, 19: 0x01a6}


def external(writing, chip=False):
    # In the VCD build the read loop is six ROM bytes later than in v7.
    pc = 0x166 if writing else (0x17a if chip else 0x174)
    for clock in range(83):
        if clock % 4:
            yield clock, pc, 'r'
            pc += 1
        else:
            address = TARGETS[clock // 4]
            # VRAM is on a different bus. The observed cartridge pins here
            # retain seven address bits from the preceding operand fetch.
            if chip and address == 0x9fff:
                address = 0x8000 | ((pc-1) & 0x7f)
            yield clock, address, 'w' if writing and address < 0xfe00 and not (chip and clock == 8) else 'r'


def check(name, record, pixels):
    events = [(int(s[:-5]), int(s[-4:], 16), s[-5]) for s in record['pins'].split()]
    if name != 'simple_scx':
        if len(events) != 83:
            return f'Expected 83 bus transfers ending at HALT, observed {len(events)}'
        for (dots, addr, op), (clock, target, direction) in zip(events, external(name == 'write_timing')):
            # Address-pin timing in complete cartridge clocks. WR on internal
            # accesses is invisible to the cartridge.
            if dots // 4 != clock or addr != target or (addr < 0xfe00 and op != direction):
                return f'Clock {clock} expects {target:04x}. Observed {op}{addr:04x} at dot {dots}'
        return None

    # The first fetch of 01AC enters HALT. The second is the interrupt's
    # discarded fetch. Match the external address sequence after the wake.
    if len(events) < 2 or events[1][1] != 0x1ac:
        return 'No HBlank wake at 01AC'
    t0 = events[1][0]
    # Two effects of the DMG/SGB STAT write can share one CPU clock.
    observed = set(((t-t0)//4, addr) for t, addr, op in events[1:] if t < t0 + 80)
    if observed != set(HBLANK.items()):
        return 'Interrupt bus sequence differs from simple_scx_00.vcd'
    times = [int(v) for v in record.get('halfDots', '').split()]
    if len(times) != 161 or [t-times[0] for t in times] != list(range(0, 320, 2)) + [912]:
        return 'Expected 159 consecutive dot steps then the next line at 456 dots'
    # Tile 03 is white, 07 maps to shade one, rows alternate every 8 lines.
    a, b = bytes([255])*24, bytes([170])*24
    expected = (((a+b)*10)*8 + ((b+a)*10)*8)*9
    if pixels != expected:
        return 'Checkerboard pixel mismatch'
    return None

BASE = 'https://raw.githubusercontent.com/wilbertpol/mooneye-gb/b78dd21f0b6d00513bdeab20f7950e897a0379b3/tests/logic-analysis/'
TRACES = {
    'external-bus/read_timing/read_timing': '8a55d3413b996e454dc4f6782d51c3ac202ef91a304ae84c5bb6020060e6c8b3',
    'external-bus/write_timing/write_timing': '5c779adae14b2abdf81983df778bb9bc5e6b72d244a492bc9b9dd30ef428045c',
    'ppu/simple_scx/simple_scx_00': 'b2db833cf28c09e5495d73dd3f40cd10f9b1d7b3d36f83bdd073c121dc8ef365',
}


def observe(raw):
    signals, pins, clocks, pixels = {}, {}, [], []
    edges = 0
    for line in raw.decode().splitlines():
        if line.startswith('$var '):
            signals[line.split()[3]] = line.split()[4]
        if not line.startswith('#'):
            continue
        changed = {signals[q[1:]]: int(q[0]) for q in line.split()[1:]}
        pins.update(changed)
        if 'ICLK' in changed:
            edges += 1
        if changed.get('CLK') == 0:
            address = sum(pins[f'A{i}'] << i for i in range(16))
            clocks.append((edges, address, pins.get('WR')))
        if changed.get('PIXCLK') == 1:
            pixels.append(edges)
    return clocks, pixels


def verify(path, raw):
    if sha256(raw).hexdigest() != TRACES[path]:
        raise SystemExit('Unexpected VCD digest')
    clocks, pulses = observe(raw)
    if path.startswith('external'):
        start = next(i for i, (_, addr, _) in enumerate(clocks) if addr == 0x3fff)
        writing = path.endswith('write_timing')
        for cycle, target, op in external(writing, chip=True):
            edge, addr, wr = clocks[start + cycle]
            if edge != clocks[start][0] + 8*cycle or addr != target or wr != int(op == 'r'):
                raise SystemExit(f'{path} discrepancy at clock {cycle}')
    else:
        start = next(i for i, (_, addr, _) in enumerate(clocks) if addr == 0x1ac)
        for cycle, target in HBLANK.items():
            edge, addr, _ = clocks[start + cycle]
            if edge != clocks[start][0] + 8*cycle or addr != target:
                raise SystemExit(f'Interrupt at clock {cycle}')
        # One priming pulse, then 159 regular PIXCLK pulses.
        if pulses[:160] != [25] + list(range(42, 360, 2)) or pulses[160] - pulses[0] != 912:
            raise SystemExit('Pixel edges differ')


if __name__ == '__main__':
    for path in TRACES:
        raw = check_output(['curl', '-fsSL', '--retry', '3', BASE + path + '.vcd'])
        verify(path, raw)
        print(path, 'verified')
