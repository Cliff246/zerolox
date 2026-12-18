#include "EMU_Display.h"

static uint8_t load8_Display_device(ZLX_EMU_Device_tag_t device, uint32_t address)
{
	FILE *output = device.p__device;

	if(address == ZLX_EMU_display_status)
		return !ferror(output);

	return 0;
}

static bool store8_Display_device(ZLX_EMU_Device_tag_t device, uint32_t address, uint8_t value)
{
	if(address != ZLX_EMU_display_data)
		return false;

	FILE *output = device.p__device;

	if(fputc(value, output) == EOF)
		return false;

	return fflush(output) == 0;
}

ZLX_EMU_Device_t ZLX_EMU_init_Display_device(FILE *output)
{
	ZLX_EMU_Device_t device =
	{
		.tag =
		{
			.type = ZLX_EMU_device_type_display,
			.p__device = output
		},
		.fn__load8 = load8_Display_device,
		.fn__store8 = store8_Display_device
	};

	return device;
}
