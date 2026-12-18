#ifndef ZLX_EMU__NIC_HEADER
#define ZLX_EMU__NIC_HEADER

#include "EMU_Device.h"

#define ZLX_EMU__NIC_BASE UINT32_C(0xffff0000)
#define ZLX_EMU__NIC_SIZE UINT32_C(0x2000)
#define ZLX_EMU__NIC_FRAME_SIZE 1518

enum
{
	ZLX_EMU__NIC_status = 0,
	ZLX_EMU__NIC_command = 1,
	ZLX_EMU__NIC_rx_length = 2,
	ZLX_EMU__NIC_tx_length = 4,
	ZLX_EMU__NIC_tx_buffer = 0x0800,
	ZLX_EMU__NIC_rx_buffer = 0x1000
};

enum
{
	ZLX_EMU__NIC_link = 1 << 0,
	ZLX_EMU__NIC_rx_ready = 1 << 1,
	ZLX_EMU__NIC_tx_busy = 1 << 2,
	ZLX_EMU__NIC_error = 1 << 3
};

enum
{
	ZLX_EMU__NIC_send = 1 << 0,
	ZLX_EMU__NIC_release_rx = 1 << 1,
	ZLX_EMU__NIC_clear_error = 1 << 2
};

// NULL or "none": disconnected. "udp:local:peer": localhost virtual cable. "tap:name": Linux only.
ZLX_EMU_Device_t ZLX_EMU_init__NIC_device(const char *backend);

#endif
