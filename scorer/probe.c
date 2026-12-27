// One invocation, one cartridge and one fresh machine. No suite names here.
// Stdout carries a measurement record followed by 160*144*3 unpadded RGB bytes.
#include "../core/Core/gb.h"
#include "../core/boot.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { DOTS = 70224, PIXELS = 160 * 144, SAMPLES = DOTS / 2 };
static GB_gameboy_t console;
static uint32_t display[256 * 224], complete[PIXELS], sound[SAMPLES];
static unsigned frames, samples;
static int opcode = -1;
static bool stopped, mix, pending;
static const uint8_t *status;
// Sample CPU address transfers from a requested trigger without modifying
// guest data. Times include the part of the current instruction just run.
static unsigned trigger;
static uint64_t before_run, origin;
static struct Transfer {
    uint32_t dots;
    uint16_t address;
    char direction;
} transfers[96];
static unsigned used;
static void sample_transfer(GB_gameboy_t *gb, uint16_t address, char direction)
{
    uint64_t now = before_run + gb->cycles_since_run;
    if (!used) {
        if (address != trigger) return;
        origin = now;
    }
    if (used < sizeof(transfers)/sizeof(transfers[0]))
        transfers[used++] = (struct Transfer){(now-origin)/2, address, direction};
}

static uint8_t tap_read(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    sample_transfer(gb, address, 'r');
    return data;
}

static bool tap_write(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    sample_transfer(gb, address, 'w');
    return true;
}

// In stand-alone SGB mode the adapter receives one shade per callback.
// Deliver a grey frame for inspection. Measure the first requested row
// after the address trigger and the first pixel of the next line.
static unsigned wanted_line, pulse_count;
static uint32_t pulse[161];

static void icd(GB_gameboy_t *gb, uint8_t pixel)
{
    if (gb->current_line >= 144 || gb->lcd_x >= 160) return;
    display[gb->current_line*160 + gb->lcd_x] = (3 - pixel) * 0x555555;
    if (!used || pulse_count >= 161) return;
    if (gb->current_line != wanted_line + pulse_count / 160) return;
    if (gb->lcd_x != pulse_count % 160) return;
    // The display executes in batches. Subtract unconsumed half-dots.
    pulse[pulse_count++] = before_run + gb->cycles_since_run - gb->display_cycles - origin;
}

static int tile_write = -1;
static uint8_t tima_reads[4];
static unsigned tima_count;
static uint8_t observe_read(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    if (address == 0xff05 && tima_count < 4) tima_reads[tima_count++] = data;
    return data;
}

static char channel4[32769];
static char lcd_changes[8193];

// Observe even a zero result in cleared VRAM. Leave the bus untouched.
static bool observe_write(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    if (address == 0x8000) tile_write = data;
    return true;
}

static void discard(GB_gameboy_t *gb, const char *line, GB_log_attributes_t attributes) {}

static void on_instruction(GB_gameboy_t *gb, uint16_t address, uint8_t op)
{
    if (op == opcode) stopped = true;
}

static void on_frame(GB_gameboy_t *gb, GB_vblank_type_t type)
{
    if (type == GB_VBLANK_TYPE_SKIPPED_FRAME) return;
    memcpy(complete, display, sizeof(complete));
    frames++;
    // Single-result cartridge RAM protocol. Wait for the busy state before
    // accepting a final status to exclude power-on data or a partial signature.
    if (status && status[1] == 0xde && status[2] == 0xb0 && status[3] == 0x61) {
        if (status[0] == 0x80) pending = true;
        else if (pending) stopped = true;
    }
}

static uint32_t rgb(GB_gameboy_t *gb, uint8_t r, uint8_t g, uint8_t b)
{
    if (mix) {
        unsigned R = r >> 3, G = g >> 3, B = b >> 3;
        r = (13 * R + 2 * G + B) >> 1;
        g = 2 * (3 * G + B);
        b = (3 * R + 2 * G + 11 * B) >> 1;
    }
    return r | (g << 8) | (b << 16);
}

static void on_sound(GB_gameboy_t *gb, GB_sample_t *s)
{
    sound[samples++ % SAMPLES] = (uint16_t)s->left | (uint32_t)(uint16_t)s->right << 16;
}

// The older test carts send ASCII on the link cable. Latch the bit when
// clocked out and commit it on the returning edge, with SI pulled high.
static bool data_out;
static unsigned bits, bytes;
static uint8_t wire[4096];
static void transmit(GB_gameboy_t *gb, bool bit) { data_out = bit; }
static bool receive(GB_gameboy_t *gb)
{
    if (bytes < sizeof(wire)) {
        wire[bytes] = wire[bytes] * 2 + data_out;
        if (++bits % 8 == 0) bytes++;
    }
    return true;
}

static int model_id(const char *tag)
{
    static const struct { const char *name; GB_model_t id; } ids[] = {
        {"DMG-0", BOOT_DMG0}, {"DMG-B", GB_MODEL_DMG_B}, {"DMG-blob", GB_MODEL_DMG_B}, {"MGB", GB_MODEL_MGB},
        {"SGB", GB_MODEL_SGB}, {"SGB2", GB_MODEL_SGB2},
        {"CGB-0", GB_MODEL_CGB_0}, {"CGB-A", GB_MODEL_CGB_A},
        {"CGB-B", GB_MODEL_CGB_B}, {"CGB-C", GB_MODEL_CGB_C},
        {"CGB-D", GB_MODEL_CGB_D}, {"CGB-E", GB_MODEL_CGB_E},
        {"AGB-A", GB_MODEL_AGB_A}
    };
    for (unsigned i = 0; i < sizeof(ids)/sizeof(*ids); ++i)
        if (!strcmp(tag, ids[i].name)) return ids[i].id;
    return -1;
}

static int measure(GB_gameboy_t *gb, uint64_t elapsed, const char *mode)
{
    unsigned changes = 0;
    for (unsigned i = 1; i < SAMPLES && i < samples; i++)
        if (sound[i] != sound[0]) changes++;

    GB_registers_t *r = GB_get_registers(gb);
    uint8_t *hram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_HRAM, NULL, NULL);
    size_t ram_size;
    uint8_t *ram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_CART_RAM, &ram_size, NULL);
    printf("{\"reg\":\"%04x%04x%04x\",\"ff82\":%u,\"audioChanges\":%u,\"samples\":%u,"
           "\"stop\":%s,\"ticks\":%" PRIu64 ",\"pc\":%u,\"frames\":%u,\"ram\":\"",
           r->bc, r->de, r->hl, hram[2], changes, samples,
           stopped ? "true" : "false", elapsed / 2, r->pc, frames);
    for (size_t i = 0; i < 4 && i < ram_size; i++) printf("%02x", ram[i]);
    if (!strcmp(mode, "vram")) {
        uint8_t *vram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_VRAM, NULL, NULL);
        printf("\",\"vram\":\"");
        for (size_t i = 0; i < 8192; i++) printf("%02x", vram[i]);
    }
    if (!strcmp(mode, "bus")) {
        uint8_t *vram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_VRAM, NULL, NULL);
        uint8_t *wram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_RAM, NULL, NULL);
        uint8_t *oam = GB_get_direct_access(gb, GB_DIRECT_ACCESS_OAM, NULL, NULL);
        printf("\",\"tima\":\"");
        for (unsigned i = 0; i < tima_count; i++) printf("%02x", tima_reads[i]);
        printf("\",\"tileWrite\":%d,\"8000\":\"%02x\",\"C003\":\"%02x\",\"FF80\":\"%02x\",\"oam\":\"",
               tile_write, vram[0], wram[3], hram[0]);
        for (size_t i = 0; i < 160; i++) printf("%02x", oam[i]);
    }
    if (!strcmp(mode, "dump")) {
        printf("\",\"dump\":\"");
        for (size_t i = 0; i < ram_size && i < 32768; i++) printf("%02x", ram[i]);
    }
    if (!strcmp(mode, "halt")) {
        printf("\",\"halted\":%s,\"ie\":%u,\"unused\":\"", gb->halted ? "true" : "false", gb->interrupt_enable);
    }
    if (!strcmp(mode, "lcd")) printf("\",\"lcd\":\"%s", lcd_changes);
    if (!strcmp(mode, "channels")) printf("\",\"ch4\":\"%s", channel4);
    if (trigger) {
        printf("\",\"pins\":\"");
        for (unsigned i = 0; i < used; ++i)
            printf("%s%u%c%04x", i ? " " : "", transfers[i].dots, transfers[i].direction, transfers[i].address);
    }
    if (pulse_count) {
        printf("\",\"halfDots\":\"");
        for (unsigned i = 0; i < pulse_count; ++i)
            printf("%s%u", i ? " " : "", pulse[i]);
    }
    printf("\",\"wire\":\"");
    for (unsigned i = 0; i < bytes; i++) printf("%02x", wire[i]);
    puts("\"}");
    uint8_t packed[3 * PIXELS];
    for (unsigned i = 0; i < PIXELS; i++) {
        packed[3*i] = complete[i];
        packed[3*i+1] = complete[i] >> 8;
        packed[3*i+2] = complete[i] >> 16;
    }
    if (fwrite(packed, 1, sizeof(packed), stdout) != sizeof(packed)) return 2;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 4 || model_id(argv[2]) < 0) {
        fputs("probe ROM MODEL DOTS [OPCODE_HEX|-] [normal|gambatte|audio|wire|bus|vram|lcd|channels|pins:ADDR|signature] [FRAME:MASK ...]\n", stderr);
        return 2;
    }
    FILE *rom = fopen(argv[1], "rb");
    if (!rom) return 2;
    fclose(rom);
    int model = model_id(argv[2]);
    uint64_t end = 2 * strtoull(argv[3], NULL, 10);
    if (argc > 4 && strcmp(argv[4], "-")) opcode = strtol(argv[4], NULL, 16);
    const char *mode = argc > 5 ? argv[5] : "normal";
    GB_gameboy_t *gb = &console;
    int scope = sscanf(mode, "pins:%x:%u", &trigger, &wanted_line);
    if (scope == 2) {
        if (model != GB_MODEL_SGB || wanted_line >= 143) return 2;
        model = GB_MODEL_SGB_NO_SFC;
    }
    start(gb, model, argv[1]);
    if (scope == 2) GB_set_icd_pixel_callback(gb, icd);
    gb->dmg_blob = !strcmp(argv[2], "DMG-blob");
    GB_set_log_callback(gb, discard);
    GB_set_turbo_mode(gb, true, true);
    GB_set_rtc_mode(gb, GB_RTC_MODE_ACCURATE);
    GB_set_border_mode(gb, GB_BORDER_NEVER);
    GB_set_pixels_output(gb, display);
    GB_set_vblank_callback(gb, on_frame);
    mix = !strcmp(mode, "gambatte") && GB_is_cgb(gb);
    GB_set_color_correction_mode(gb, GB_COLOR_CORRECTION_DISABLED);
    GB_set_palette(gb, &GB_PALETTE_GREY);
    GB_set_rgb_encode_callback(gb, rgb);
    GB_set_emulate_joypad_bouncing(gb, false);
    if (!strcmp(mode, "bus")) {
        GB_set_write_memory_callback(gb, observe_write);
        GB_set_read_memory_callback(gb, observe_read);
    }
    if (opcode >= 0) GB_set_execution_callback(gb, on_instruction);
    if (!strcmp(mode, "audio")) {
        GB_set_highpass_filter_mode(gb, GB_HIGHPASS_OFF);
        GB_set_interference_volume(gb, 0);
        GB_apu_set_sample_callback(gb, on_sound);
        GB_set_sample_rate_by_clocks(gb, 4);
    }
    if (!strcmp(mode, "wire")) {
        GB_set_serial_transfer_bit_start_callback(gb, transmit);
        GB_set_serial_transfer_bit_end_callback(gb, receive);
    }
    if (!strcmp(mode, "signature")) {
        size_t n;
        uint8_t *cart = GB_get_direct_access(gb, GB_DIRECT_ACCESS_CART_RAM, &n, NULL);
        if (n >= 4) status = cart;
    }
    uint64_t elapsed = 0;
    if (scope > 0) {
        GB_set_read_memory_callback(gb, tap_read);
        GB_set_write_memory_callback(gb, tap_write);
        while (elapsed < end) {
            before_run = elapsed;
            elapsed += GB_run(gb);
        }
    }
    if (!strcmp(mode, "lcd")) {
        // Observe the LCD controller after instructions changing LCDC.
        uint8_t old = GB_safe_read_memory(gb, 0xff40);
        size_t n = 0;
        while (elapsed < end) {
            elapsed += GB_run(gb);
            uint8_t lcdc = GB_safe_read_memory(gb, 0xff40);
            if (lcdc == old) continue;
            if (n + 5 >= sizeof(lcd_changes)) return 2;
            n += snprintf(lcd_changes+n, 6, "%02x%02x%x", lcdc,
                          GB_safe_read_memory(gb, 0xff44),
                          GB_safe_read_memory(gb, 0xff41) & 3);
            old = lcdc;
        }
    }
    if (!strcmp(mode, "channels")) {
        // Latch the fourth DAC every 64 dots. Color exposes PCM34.
        // On DMG, read NR52 to clock any pending audio before sampling.
        size_t n = 0;
        for (uint64_t t=128; t<=end; t+=128) {
            while (elapsed<t) elapsed+=GB_run(gb);
            if (n >= sizeof(channel4)-1) return 2;
            if (!GB_is_cgb(gb)) (void) GB_safe_read_memory(gb, 0xff26);
            uint8_t level = GB_is_cgb(gb) ? GB_safe_read_memory(gb, 0xff77) >> 4 :
                            GB_get_channel_amplitude(gb, GB_NOISE);
            channel4[n++] = "0123456789abcdef"[level & 15];
        }
    }
    if (!strcmp(mode, "polls")) {
        // A fresh invocation, one uninterrupted run. Sample at 10 Hz,
        // retaining the most recent whole LCD frame. Never score here.
        unsigned hz = argc == 7 ? strtoul(argv[6],NULL,10) : 4194304;
        if (hz < 10) return 2;
        for(uint64_t n=1;;n++){
            uint64_t target = (n*hz+5)/10*2;
            if(target>end)break;
            while(elapsed<target)elapsed+=GB_run(gb);
            if(measure(gb,elapsed,mode))return 2;
        }
        GB_free(gb);
        return 0;
    }
    for (int i = argc < 6 ? argc : 6; i <= argc && !stopped; i++) {
        uint64_t target = end;
        double frame; unsigned mask;
        if (i < argc) {
            if (sscanf(argv[i], "%lf:%u", &frame, &mask) != 2 || !(frame >= 0 && frame <= 1000000) || mask > 255) return 2;
            target = frame * (2ull * DOTS);
            if (target > end) return 2;
        }
        while (elapsed < target && !stopped) elapsed += GB_run(gb);
        if (i < argc) GB_set_key_mask(gb, mask);
    }
    int result=measure(gb,elapsed,mode);
    GB_free(gb);
    return result;
}
