// Pointer-free host interface. One WebAssembly instance per console.
#include "boot.h"
#include <stdlib.h>
#include <string.h>
#define EX(name) __attribute__((export_name(#name)))
__attribute__((import_module("cable"),import_name("edge"))) int cable_edge(int out);
extern uint64_t pocket_seed(void);
extern void pocket_reseed(uint64_t);
extern uint32_t pocket_noise(void);
extern void pocket_renoise(uint32_t);
static GB_gameboy_t g;
enum { N=160*144, LIMIT=8<<20 };
static uint32_t pixels[N], screen[N];
static uint8_t hits[512];
// A passive monitor, kept outside saved hardware state.
static uint8_t channels[2048][4];
static unsigned cursor;
static bool monitoring;
static GB_sample_t audio[4096];
static int count;
static struct {
    int debt, out, held;
    uint32_t frames;
    uint64_t ticks, seed;
    uint32_t noise;
} clockwork;
static uint8_t *rom;
static size_t length;
static uint8_t packet[512*1024];

static uint32_t encode(GB_gameboy_t *gb,uint8_t r,uint8_t g,uint8_t b){
    return 0xff000000u | (b<<16) | (g<<8) | r;
}
static void vblank(GB_gameboy_t *gb,GB_vblank_type_t type){
    if(type!=GB_VBLANK_TYPE_SKIPPED_FRAME && type!=GB_VBLANK_TYPE_REPEAT){
        memcpy(screen,pixels,sizeof(screen));
        clockwork.frames++;
    }
}
static void sample(GB_gameboy_t *gb,GB_sample_t *s){
    if(count<4096)audio[count++]=*s;
    if(monitoring){
        for(int i=0;i<4;i++)channels[cursor][i]=GB_get_channel_amplitude(gb,i);
        cursor=(cursor+1)&2047;
    }
}
static uint8_t readbus(GB_gameboy_t *gb,uint16_t addr,uint8_t data){
    if (hits[addr>>8]<255)hits[addr>>8]++;
    return data;
}
static bool writebus(GB_gameboy_t *gb,uint16_t addr,uint8_t data){
    hits[256+(addr>>8)]=255;
    return true;
}
static void outgoing(GB_gameboy_t *gb,bool bit){clockwork.out=bit;}
static bool incoming(GB_gameboy_t *gb){return !!cable_edge(clockwork.out);}

EX(reserve) uint8_t *reserve(unsigned n){
    if(n<0x150 || n>LIMIT || rom)return 0;
    length=n;
    return rom=malloc(length);
}
EX(boot) int boot(int model){
    if(!rom)return 0;
    start_bytes(&g,model==3?GB_MODEL_DMG_B:model,rom,length);
    g.dmg_blob=model==3;
    free(rom);
    GB_set_emulate_joypad_bouncing(&g,false);
    GB_set_border_mode(&g,GB_BORDER_NEVER);
    GB_set_pixels_output(&g,pixels);
    GB_set_vblank_callback(&g,vblank);
    GB_set_color_correction_mode(&g,GB_COLOR_CORRECTION_DISABLED);
    GB_set_palette(&g,&GB_PALETTE_GREY);
    GB_set_rgb_encode_callback(&g,encode);
    GB_set_highpass_filter_mode(&g,GB_HIGHPASS_ACCURATE);
    GB_set_interference_volume(&g,0);
    GB_apu_set_sample_callback(&g,sample);
    GB_set_sample_rate(&g,48000);
    GB_set_serial_transfer_bit_start_callback(&g,outgoing);
    GB_set_serial_transfer_bit_end_callback(&g,incoming);
    return 1;
}
EX(channels) uint8_t *get_channels(void){return &channels[0][0];}
EX(cursor) unsigned channel_position(void){return cursor;}
EX(trace) void trace(int active){
    monitoring=active;
    memset(channels,0,sizeof channels);
    memset(hits,0,sizeof hits);
    GB_set_read_memory_callback(&g,active?readbus:NULL);
    GB_set_write_memory_callback(&g,active?writebus:NULL);
}
EX(press) void press(uint8_t mask){
    clockwork.held=mask;
    GB_set_key_mask(&g,mask);
}
// GB_run reports half-dots. Carry the last instruction's excess forward.
EX(step) int step(unsigned dots){
    int due=dots*2-clockwork.debt;
    count=0;
    clockwork.ticks+=dots;
    while(due>0)due-=(int)GB_run(&g);
    clockwork.debt=-due;
    return count;
}
EX(lineOut) int lineOut(void){return GB_serial_get_data_bit(&g);}
EX(lineIn) void lineIn(int bit){GB_serial_set_data_bit(&g,bit);}
EX(read) int peek(uint16_t addr){return GB_safe_read_memory(&g,addr);}
EX(sound) GB_sample_t *sound(void){return audio;}
EX(lcd) uint32_t *lcd(void){return screen;}
EX(tiles) uint8_t *tiles(void){return g.vram;}
EX(hits) uint8_t *access_map(void){return hits;}
EX(amplitude) int amplitude(int i){return GB_get_channel_amplitude(&g,i);}
EX(volume) int volume(int i){return GB_get_channel_volume(&g,i);}
EX(frames) unsigned frames(void){return clockwork.frames;}
EX(buttons) int buttons(void){return clockwork.held;}
EX(time) uint64_t now(void){return clockwork.ticks;}
EX(packet) uint8_t *buffer(void){return packet;}

// Copy state by field group, omitting the cart image, callbacks and all host
// pointers. Include both LCD planes, the sound filter history and input latches.
static size_t transfer(bool load){
    uint8_t *p=packet;
    if(!load){clockwork.seed=pocket_seed();clockwork.noise=pocket_noise();}
    size_t ram=g.ram_size,vram=g.vram_size,sram=g.mbc_ram_size;
    GB_model_t model=g.model;
#define MOVE(a,n) do{size_t k=(n); if(k){if(k>sizeof(packet)-(p-packet))return 0; \
        if(load)memcpy((a),p,k);else memcpy(p,(a),k);p+=k;}}while(0)
#define FIELD(a) MOVE(&(a),sizeof(a))
#define SPAN(a,b) MOVE(&g.a,offsetof(GB_gameboy_t,b)-offsetof(GB_gameboy_t,a))
    FIELD(clockwork);
    MOVE(&g,GB_SECTION_OFFSET(unsaved));
    if(g.ram_size!=ram||g.vram_size!=vram||g.mbc_ram_size!=sram||g.model!=model)return 0;
    FIELD(g.pending_cycles);
    SPAN(background_palettes_rgb,dmg_palette);
    SPAN(keys,border_mode);
    SPAN(joyp_accessed,last_sync);
    FIELD(g.cycles_since_last_sync);
    MOVE(&g.apu_output,offsetof(GB_apu_output_t,sample_callback));
    FIELD(g.apu_output.square_sweep_disable_stepping);
    SPAN(rumble_on_cycles,running_thread_id);
    MOVE(g.ram,ram);
    MOVE(g.vram,vram);
    MOVE(g.mbc_ram,sram);
    FIELD(pixels);
    FIELD(screen);
    if(load){
        pocket_reseed(clockwork.seed);
        pocket_renoise(clockwork.noise);
        count=0;
        memset(hits,0,sizeof(hits));
        memset(channels,0,sizeof(channels));
    }
    return p-packet;
}
EX(save) int save(void){return transfer(false);}
EX(load) int restore(void){return transfer(true);}

// Cartridge data survives a hard restart. Ordinary SRAM is byte-for-byte
// cartridge RAM. Clocked cartridges append the emulated oscillator phase.
// Keep host time out of the private battery file as well as the full state.
EX(battery) int battery(int load){
    if(!GB_save_battery_size(&g))return 0;
    uint8_t *p=packet;
    MOVE(g.mbc_ram,g.mbc_ram_size);
    if(g.cartridge_type->has_rtc || g.cartridge_type->mbc_type==GB_HUC3){
        MOVE(GB_GET_SECTION(&g,rtc),GB_SECTION_SIZE(rtc));
        if(g.cartridge_type->mbc_type==GB_HUC3){
            FIELD(g.huc3.minutes);FIELD(g.huc3.days);
            FIELD(g.huc3.alarm_minutes);FIELD(g.huc3.alarm_days);
            FIELD(g.huc3.alarm_enabled);
        }
    }
    return p-packet;
}
