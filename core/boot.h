#pragma once
#include "Core/gb.h"
// Early monochrome register and I/O preset on the DMG-B core.
#define BOOT_DMG0 ((GB_model_t)0)
void start(GB_gameboy_t *gb,GB_model_t model,const char *path);
void start_bytes(GB_gameboy_t *gb,GB_model_t model,const uint8_t *bytes,size_t size);
