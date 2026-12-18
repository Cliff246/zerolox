#ifndef ZLX_EMU_NIC_HEADER
#define ZLX_EMU_NIC_HEADER

#include "EMU_Device.h"

#define ZLX_EMU_NIC_BASE UINT32_C(0xffff0000)
#define ZLX_EMU_NIC_SIZE UINT32_C(0x2000)
#define ZLX_EMU_NIC_FRAME_SIZE 1518

enum
{
	ZLX_EMU_nic_status = 0,
	ZLX_EMU_nic_command = 1,
	ZLX_EMU_nic_rx_length = 2,
	ZLX_EMU_nic_tx_length = 4,
	ZLX_EMU_nic_tx_buffer = 0x0800,
	ZLX_EMU_nic_rx_buffer = 0x1000
};

enum
{
	ZLX_EMU_nic_link = 1 << 0,
	ZLX_EMU_nic_rx_ready = 1 << 1,
	ZLX_EMU_nic_tx_busy = 1 << 2,
	ZLX_EMU_nic_error = 1 << 3
};

enum
{
	ZLX_EMU_nic_send = 1 << 0,
	ZLX_EMU_nic_release_rx = 1 << 1,
	ZLX_EMU_nic_clear_error = 1 << 2
};

// NULL or "none": disconnected. "udp:local:peer": localhost virtual cable. "tap:name": Linux only.
ZLX_EMU_Device_t ZLX_EMU_init_NIC_device(const char *backend);

#endif
