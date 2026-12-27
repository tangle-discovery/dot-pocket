# Where the 49 cartridges stopped

The [complete results](../score.json) contain all 4,510 ROMs. Forty have an observed mismatch or deadline failure. Nine lack a verified verdict. The [bench](../bench.html) accepts a filename as a search. The notes below use the measured reasons recorded by the runner.

## Overlapping transfers (16)

One cartridge can have two captures. Both must match in full. A 256-byte object dump includes the area beyond the last sprite. A 512-byte video dump includes more than the first 160 bytes. See [the disputed byte](bus.md).

**`gambatte/oamdma/oamdma_src80_oambusy_dumper_1.gbc`**

DMG-B First 160 bytes differ in 160-byte oamdma_src80_oambusy_dumper_1 capture

**`gambatte/oamdma/oamdmasrc8000_gdmasrcC000_2xgdmalen09_oamdumper_1.gbc`**

CGB-C First 160 bytes differ in 160-byte oamdmasrc8000_gdmasrcC000_2xgdmalen09_oamdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_ds_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_ds_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrc0000_gdmalen13_oamdumper_ds_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrc0000_gdmalen13_oamdumper_ds_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrc0000_gdmalen13_vramdumper_ds_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 512-byte oamdmasrcC000_gdmasrc0000_gdmalen13_vramdumper_ds_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_2xgdmalen09_oamdumper_1.gbc`**

CGB-C First 160 bytes differ in 160-byte oamdmasrcC000_gdmasrcC000_2xgdmalen09_oamdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_2.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_2 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_2.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_2 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_3.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 256-byte oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_3 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 512-byte oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_ds_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 512-byte oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_ds_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC0F0_gdmalen13_oamdumper_1.gbc`**

CGB-C First 160 bytes differ in 256-byte oamdmasrcC000_gdmasrcC0F0_gdmalen13_oamdumper_1 capture

**`gambatte/oamdma/oamdmasrcC000_gdmasrcC0F0_gdmalen13_vramdumper_1.gbc`**

CGB-C First 160 bytes match. Later bytes differ in 512-byte oamdmasrcC000_gdmasrcC0F0_gdmalen13_vramdumper_1 capture

## Legacy palette pictures (14)

These files have no active hardware suffix. We keep them as CGB-C expectations. Ten disagree everywhere. Four disagree on all but one pixel per line. Reversing the palette would leave those four wrong. The right console and intended rendering for these unlabelled PNGs remain uncertain.

**`gambatte/dmgpalette_during_m3/dmgpalette_during_m3_1.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_1.png. First at (0,0) got #f8f8f8, expected #000000

**`gambatte/dmgpalette_during_m3/dmgpalette_during_m3_2.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_2.png. First at (0,0) got #f8f8f8, expected #000000

**`gambatte/dmgpalette_during_m3/dmgpalette_during_m3_3.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_3.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/dmgpalette_during_m3_4.gb`**

CGB-C 22896 pixels differ from dmgpalette_during_m3_4.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/dmgpalette_during_m3_5.gb`**

CGB-C 22896 pixels differ from dmgpalette_during_m3_5.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/lycint_dmgpalette_during_m3_1.gb`**

CGB-C 23040 pixels differ from lycint_dmgpalette_during_m3_1.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/lycint_dmgpalette_during_m3_2.gb`**

CGB-C 23040 pixels differ from lycint_dmgpalette_during_m3_2.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/lycint_dmgpalette_during_m3_3.gb`**

CGB-C 23040 pixels differ from lycint_dmgpalette_during_m3_3.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/lycint_dmgpalette_during_m3_4.gb`**

CGB-C 23040 pixels differ from lycint_dmgpalette_during_m3_4.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/scx3/dmgpalette_during_m3_1.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_1.png. First at (0,0) got #f8f8f8, expected #000000

**`gambatte/dmgpalette_during_m3/scx3/dmgpalette_during_m3_2.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_2.png. First at (0,0) got #f8f8f8, expected #000000

**`gambatte/dmgpalette_during_m3/scx3/dmgpalette_during_m3_3.gb`**

CGB-C 23040 pixels differ from dmgpalette_during_m3_3.png. First at (0,0) got #f8f8f8, expected #000000

**`gambatte/dmgpalette_during_m3/scx3/dmgpalette_during_m3_4.gb`**

CGB-C 22896 pixels differ from dmgpalette_during_m3_4.png. First at (0,0) got #000000, expected #f8f8f8

**`gambatte/dmgpalette_during_m3/scx3/dmgpalette_during_m3_5.gb`**

CGB-C 22896 pixels differ from dmgpalette_during_m3_5.png. First at (0,0) got #000000, expected #f8f8f8

## Missing evidence (9)

A missing verdict counts against the score. See [the inventory](pictures.json) for additional pictures with inactive tags. The runner exercises them separately without turning them into official expectations.

**`gambatte/bgtiledata/bgtiledata_spx08_ds_1.gbc`**

CGB-C No active output tag or reference image in v7.0

**`gambatte/bgtiledata/bgtiledata_spx08_ds_2.gbc`**

CGB-C No active output tag or reference image in v7.0

**`gambatte/m0enable/lycdisable_ff45_ds_2_xout0.gbc`**

CGB-C No active output tag or reference image in v7.0

**`gambatte/sound/ch1_duty0_to_duty3_pos3_1_dmg08_cgb_xoutaudio1.gbc`**

CGB-C No active output tag or reference image in v7.0

**`gambatte/sprites/sprite_late_enable_spx19_2_dmg08_xout0.gb`**

DMG-B No active output tag or reference image in v7.0

**`gbmicrotest/dma_basic.gb`**

DMG-B VRAM DMA overlaps LCD reads. No hardware OAM dump resolves the bus conflicts.

**`gbmicrotest/ppu_scx_vs_bgp.gb`**

DMG-B No hardware picture resolves the fine-scroll change during the first fetch.

**`gbmicrotest/temp.gb`**

DMG-B One NOP followed by padding. No result to check.

**`mooneye-test-suite/utils/bootrom_dumper.gb`**

DMG-B A boot ROM dump requires firmware. This machine starts at cartridge entry.

## Other mismatches (7)

These observations describe the failure. A root cause is not established for every case. The [runner notes](../scorer/README.md) explain the text buffer overflow and the animated Fairylake reference.

**`age-test-roms/oam/oam-write-dmgC.gb`**

DMG-blob registers yielded 006b14069810, expected 0305080d1522

**`blargg/oam_bug/rom_singles/7-timing_effect.gb`**

DMG-B Still busy at A000 at the suite deadline. Guest text crosses BFFF into executable RAM, see scorer/oam_trace.py

**`gambatte/ly0/lycint152_lyc153irq_late_retrigger_2_dmg08_cgb04c_outE0.gbc`**

DMG-B glyphs yielded E2, expected E0

**`gambatte/scx_during_m3/old/offset_3/scx_during_m3_ds_3.gbc`**

CGB-C 429 pixels differ from scx_during_m3_ds_3.png. First at (141,1) got #000000, expected #f8f8f8

**`gbmicrotest/halt_op_dupe_delay.gb`**

DMG-B FF82 yielded ff, expected 01

**`gbmicrotest/stat_write_glitch_l154_d.gb`**

DMG-B FF82 yielded ff, expected 01

**`scribbltests/fairylake/fairylake.gb`**

MGB GIF differs at frame interval 254. See scorer/README.md / MGB GIF differs at frame interval 648. See scorer/README.md / MGB GIF differs at frame interval 1053. See scorer/README.md

## Additional memory captures (3)

A single measured power-up image cannot describe every chip. Register, unused memory and power-up RAM values are compared byte for byte, without masking differences between units.

**`gambatte/fexx_ffxx_dumper.gbc`**

DMG-B 512-byte cartridge RAM differs from fexx_ffxx_dumper diagnostic capture / CGB-C 512-byte cartridge RAM differs from fexx_ffxx_dumper diagnostic capture

**`gambatte/fexx_read_reset_set_dumper.gbc`**

DMG-B 768-byte cartridge RAM differs from fexx_read_reset_set_dumper diagnostic capture / CGB-C 768-byte cartridge RAM differs from fexx_read_reset_set_dumper diagnostic capture

**`gambatte/wram_dumper.gbc`**

DMG-B 32768-byte cartridge RAM differs from wram_dumper diagnostic capture / CGB-C 32768-byte cartridge RAM differs from wram_dumper diagnostic capture

