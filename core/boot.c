// Power up at the cartridge entry point.
// SPDX-License-Identifier: MIT
// See Pan Docs, Power-Up Sequence.
// No console firmware is read. Unspecified RAM and phases use a fixed seed.
#include "boot.h"
#include "Core/random.h"
#include <stdlib.h>
#include <string.h>

static void quiet(GB_gameboy_t *g,const char *s,GB_log_attributes_t a){}

static void power(GB_gameboy_t *g,GB_model_t m){
    // DMG-0 selects the early boot sequence only. Subsequent hardware
    // behavior uses the DMG-B model.
    if (m == BOOT_DMG0) m = GB_MODEL_DMG_B;
    /* Power-up memory varies by specimen. Use repeatable ASCII seeds
       "dots" for DMG and "dot" elsewhere, keeping the core RAM bias. */
    GB_random_seed(m == GB_MODEL_DMG_B ? 0x646f7473 : 0x646f74);
    GB_init(g,m);
    // Model a repeatable DMG power-on by the majority bit in each
    // 256-byte WRAM page. A11 reverses the A8 polarity on each half.
    // This is a page model, not a copy of a particular unit's RAM.
    if (m == GB_MODEL_DMG_B) {
        for (unsigned i=0; i<g->ram_size; i++)
            g->ram[i] = ((i >> 11) ^ (i >> 8)) & 1 ? 0xff : 0;
    }
    GB_set_log_callback(g,quiet);
    GB_set_rtc_mode(g,GB_RTC_MODE_ACCURATE);
    g->last_rtc_second=0;
    GB_set_turbo_mode(g,true,true);
}

// Send the header through the core's JOYP receiver before writing FF50.
// Each packet has an ID, a wrapping sum and 14 data bytes, padded with zeros.
static uint16_t sgb_header(GB_gameboy_t *g)
{
    unsigned ones = 0;
    unsigned offset = 0x104;
    for (unsigned id = 0xf1; id <= 0xfb; id += 2) {
        uint8_t packet[16] = {(uint8_t)id};
        for (unsigned i = 2; i < sizeof(packet) && offset < 0x150; ++i) {
            packet[i] = g->rom[offset++];
            packet[1] += packet[i];
        }
        GB_write_memory(g, 0xff00, 0x00);
        GB_write_memory(g, 0xff00, 0x30);
        for (unsigned i = 0; i < sizeof(packet); ++i) {
            for (unsigned bit = 0; bit < 8; ++bit) {
                bool one = (packet[i] >> bit) & 1;
                ones += one;
                GB_write_memory(g, 0xff00, one ? 0x10 : 0x20);
                GB_write_memory(g, 0xff00, 0x30);
            }
        }
        GB_write_memory(g, 0xff00, 0x20); // Stop bit
        GB_write_memory(g, 0xff00, 0x30);
    }

    // Each one saves an M-cycle. VBlank polling preserves the remainder
    // modulo eight M-cycles. Phase inferred from Whichboot and Mooneye.
    return 0xd844 + 4 * ((4 - ones) & 7);
}

static void enter(GB_gameboy_t *g,bool dmg0){
    bool color=GB_is_cgb(g), agb=g->model>=GB_MODEL_AGB_A;
    bool sgb=g->sgb!=NULL;
    bool native=color && (g->rom[0x143]&128);
    g->sp=0xfffe;
    g->pc=0x100;
    g->af=(g->model==GB_MODEL_MGB||g->model==GB_MODEL_SGB2?0xff00:0x0100)
          | (sgb?0:g->rom[0x14d]?0xb0:0x80);
    g->bc=sgb?0x14:0x13;
    g->de=sgb?0:0xd8;
    g->hl=sgb?0xc060:0x014d;
    if (dmg0) {
        g->af=0x0100;
        g->bc=0xff13;
        g->de=0x00c1;
        g->hl=0x8403;
    }
    if (sgb) g->sgb->intro_animation=GB_SGB_INTRO_ANIMATION_LENGTH;

    if (color){
        g->af=agb?0x1100:0x1180;
        g->bc=agb?0x100:0;
        g->de=native?0xff56:8;
        g->hl=native?0x000d:0x007c;
        // The fade finishes at RGB555 white, with the unused bit clear.
        for (unsigned i=0; i<64; ++i) g->background_palettes_data[i]=i%2?0x7f:0xff;
        memset(g->oam,0,sizeof(g->oam));
        memset(g->ram+8192,0,4096);
        if (native) g->io_registers[GB_IO_SC]=0x7f;
        else {
            const uint8_t bg[8]={255,127,239,27,128,97,0,0};
            const uint8_t obj[8]={255,127,31,66,242,28,0,0};
            memcpy(g->background_palettes_data,bg,8);
            memcpy(g->object_palettes_data,obj,8);
            memcpy(g->object_palettes_data+8,obj,8);
            GB_write_memory(g,0xff6c,1);
        }
        GB_write_memory(g,0xff68,native?0x80:0x88);
        GB_write_memory(g,0xff6a,native?0x81:0x90);
        GB_write_memory(g,0xff4c,native?0x80:4);
    }

    // On a real boot the header bitmap is expanded into the low tile plane.
    // Some cartridges replace just the other plane after the handoff.
    for(unsigned i=0;i<96;i++){
        unsigned nibble=g->rom[0x104+i/2] >> ((i&1)?0:4);
        unsigned row=0;
        for(int b=3;b>=0;b--) row=row*4+3*((nibble>>b)&1);
        g->vram[16+i*4]=g->vram[18+i*4]=row;
    }
    const uint8_t registered[8]={60,66,185,165,185,165,66,60};
    if(!dmg0){
        for(unsigned i=0;i<8;i++) g->vram[0x190+2*i]=registered[i];
    }
    if(!color){
        for(int i=0;i<24;i++)g->vram[0x1904+i%12+32*(i/12)]=1+i;
        if(!dmg0) g->vram[0x1910]=25;
    }

    // DIV at the boundary just before the first cartridge opcode.
    // The color startup path takes longer in compatibility mode.
    uint16_t phase = dmg0 ? 0x1830 : 0xabcc;
    if (sgb) {
        phase = sgb_header(g);
    } else if (color) {
        GB_write_memory(g, 0xff00, 0x30);
        if (g->model == GB_MODEL_CGB_0) phase = native ? 0x20a8 : 0x2884;
        // The CGB-C native path hands off one M-cycle later than
        // previously assumed. Compatibility mode has its own boot path.
        else if (g->model == GB_MODEL_CGB_C && native) phase = 0x1ea0;
        else if (agb) phase = native ? 0x1ea0 : 0x267c;
        else phase = native ? 0x1e9c : 0x2678;
    }
    GB_write_memory(g, 0xff50, g->af >> 8);

    GB_write_memory(g,0xff26,0x80);
    GB_write_memory(g,0xff11,0x80);
    GB_write_memory(g,0xff12,0xf3);
    GB_write_memory(g,0xff25,0xf3);
    GB_write_memory(g,0xff24,0x77);
    if(!sgb){
        GB_write_memory(g,0xff13,0xc1);
        GB_write_memory(g,0xff14,0x87);
        if (color) {
            // The last pulse has faded by the end of color startup.
            // NR52 still reports a live channel. A retrigger reloads NR12.
            g->apu.square_channels[GB_SQUARE_1].current_volume = 0;
            g->apu.square_channels[GB_SQUARE_1].envelope_clock.locked = true;
        }
    }

    // Run the divider during LCD startup so the serial and audio clocks
    // see its edges. One normal-speed CPU clock advances it by one dot.
    /* The DMG-B LCDC write takes effect on the last dot of a machine
       cycle. GBMicrotest poweron_stat and hblank_int_scx place the
       first guest opcode 70,165 dots after that edge. Keep DIV aligned. */
    int lead = g->model == GB_MODEL_DMG_B ? 3 : 0;
    int dots = color ? 66000 : lead ? 70165 : 70176;
    // Whichboot puts DMG-0 on line 145. The dot within it is estimated.
    if (dmg0) dots = 145 * 456 + 101;
    g->div_counter = (uint16_t)(phase - dots - lead);
    if (lead) GB_advance_cycles(g, lead);
    GB_write_memory(g,0xff47,0xfc);
    GB_set_rendering_disabled(g,true);
    if (native && !agb && g->model != GB_MODEL_CGB_0) {
        // Native CGB hands off 172 dots into line 144, inferred from
        // the first mode 3 to 0 transition at several scroll offsets.
        // Move LCD enable alone so DIV and sound keep their full warmup.
        const int lcd_dots = 144 * 456 - GB_LCD_FIRST_LINE_SHORTENING + 172;
        while (dots > lcd_dots) {
            int n = dots - lcd_dots > 32 ? 32 : dots - lcd_dots;
            GB_advance_cycles(g, n);
            dots -= n;
        }
    }
    GB_write_memory(g,0xff40,0x91);
    // Advance the real LCD state machine into vertical blank.
    while (dots > 0) {
        int n = dots > 32 ? 32 : dots;
        GB_advance_cycles(g, n);
        dots -= n;
    }
    // The pulse timer was already running before LCD enable on hardware.
    // At handoff, bound its residual phase with both edges of Gambatte's
    // ch1_init_pos pairs. Counts are in 2 MHz ticks, inclusive of zero.
    if ((g->model == GB_MODEL_DMG_B && !dmg0) || (g->model == GB_MODEL_CGB_C && native)) {
        g->apu.square_channels[0].current_sample_index = 7;
        g->apu.square_channels[0].sample_countdown = color ? 41 : 121;
        g->apu.square_duty_output[0] = true;
    }
    g->io_registers[GB_IO_IF]=1;
    GB_set_rendering_disabled(g,false);
}

void start_bytes(GB_gameboy_t *g,GB_model_t m,const uint8_t *bytes,size_t n){
    power(g,m);
    GB_load_rom_from_buffer(g,bytes,n);
    enter(g,m == BOOT_DMG0);
}

#ifndef __wasm__
void start(GB_gameboy_t *g,GB_model_t m,const char *path){
    power(g,m);
    if(GB_load_rom(g,path)) exit(2);
    enter(g,m == BOOT_DMG0);
}
#endif
