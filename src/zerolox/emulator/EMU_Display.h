#ifndef ZLX_EMU_DISPLAY_HEADER
#define ZLX_EMU_DISPLAY_HEADER

#include "EMU_Device.h"
#include <stdio.h>

#define ZLX_EMU_DISPLAY_BASE UINT32_C(0xffff2000)
#define ZLX_EMU_DISPLAY_SIZE UINT32_C(2)

enum
{
	ZLX_EMU_display_data = 0,
	ZLX_EMU_display_status = 1
};

// The caller owns the output stream.
ZLX_EMU_Device_t ZLX_EMU_init_Display_device(FILE *output);

#endif
