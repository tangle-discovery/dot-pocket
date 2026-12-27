#!/bin/sh
set -eu
cd "$(dirname "$0")"
flags='-Wno-multichar -O3 -std=gnu11 -fno-strict-aliasing -fwrapv -D_GNU_SOURCE -DNDEBUG -DGB_INTERNAL -DGB_DISABLE_TIMEKEEPING -DGB_DISABLE_DEBUGGER -DGB_DISABLE_CHEATS -DGB_DISABLE_REWIND -DGB_VERSION="1.0.5" -I.'
src='boot.c Core/apu.c Core/camera.c Core/display.c Core/gb.c Core/joypad.c Core/mbc.c Core/memory.c Core/printer.c Core/random.c Core/rumble.c Core/save_state.c Core/sgb.c Core/sm83_cpu.c Core/timing.c Core/workboy.c'
case "${1:-wasm}" in
  probe) ${CC:-cc} $flags $src ../scorer/probe.c -lm -o ../scorer/probe ;;
  wasm) ${ZIG:-zig} cc -target wasm32-wasi -mexec-model=reactor -flto -g0 -Wl,--strip-all $flags $src bridge.c -o machine.wasm ;;
  *) echo "Usage: sh core/build.sh [probe|wasm]" >&2; exit 1 ;;
esac
