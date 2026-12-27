"""Optional witness for the standalone OAM test's cartridge RAM overflow."""
from pathlib import Path
import argparse
import shutil
import subprocess
from tempfile import TemporaryDirectory
from score import SITE, extract

WATCH = r'''
#include "boot.h"
#include <stdio.h>

static GB_gameboy_t gb;
static uint32_t display[160 * 144];
static unsigned elapsed;
static unsigned samples;

static bool observe(GB_gameboy_t *g, uint16_t address, uint8_t value)
{
    if ((address == 0xbfff || address == 0xc000 || address == 0xc003) && samples++ < 12)
        printf("%9u  %04x  %04x  %02x\n", elapsed, g->pc, address, value);
    return true;
}

int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    start(&gb, GB_MODEL_DMG_B, argv[1]);
    GB_set_pixels_output(&gb, display);
    GB_set_write_memory_callback(&gb, observe);
    puts("dots       PC    addr  data");
    while (elapsed < 4194304u * 16) elapsed += GB_run(&gb) / 2;
    GB_free(&gb);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        extract(work, args.zip)
        shutil.copytree(SITE / 'core', work / 'core')
        (work / 'scorer').mkdir()
        (work / 'scorer/probe.c').write_text(WATCH)
        subprocess.run(['sh', 'core/build.sh', 'probe'], cwd=work, check=True)
        subprocess.run(['scorer/probe', 'blargg/oam_bug/rom_singles/7-timing_effect.gb'],
                       cwd=work, check=True)


if __name__ == '__main__':
    main()
