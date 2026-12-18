#include "EMU__NIC.h"
#include "MY_commons.h"
#include <stdlib.h>
#include <string.h>

#ifndef _WIN32
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#endif

#if defined(__linux__) && !defined(_WIN32)
#include <sys/ioctl.h>
#include <net/if.h>
#include <linux/if_tun.h>
#endif

typedef struct ZLX_EMU__NIC
{
	int fd;
	uint8_t status;
	uint16_t tx_length;
	uint16_t rx_length;
	uint8_t a__tx[ZLX_EMU__NIC_FRAME_SIZE];
	uint8_t a__rx[ZLX_EMU__NIC_FRAME_SIZE];
}ZLX_EMU__NIC_t;

#ifndef _WIN32
static int open_udp__NIC(const char *ports)
{
	char *end;
	unsigned long local = strtoul(ports, &end, 10);

	if(ports == end || *end != ':' || local == 0 || local > UINT16_MAX)
		return -1;

	ports = end + 1;
	unsigned long peer = strtoul(ports, &end, 10);

	if(ports == end || *end || peer == 0 || peer > UINT16_MAX || local == peer)
		return -1;

	int fd = socket(AF_INET, SOCK_DGRAM, 0);
	if(fd < 0)
		return -1;

	struct sockaddr_in address = {0};
	address.sin_family = AF_INET;
	address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	address.sin_port = htons((uint16_t)local);

	if(bind(fd, (struct sockaddr *)&address, sizeof(address)) < 0)
	{
		close(fd);
		return -1;
	}

	address.sin_port = htons((uint16_t)peer);
	if(connect(fd, (struct sockaddr *)&address, sizeof(address)) < 0)
	{
		close(fd);
		return -1;
	}

	return fd;
}
#endif

#if defined(__linux__) && !defined(_WIN32)
static int open_tap__NIC(const char *name)
{
	if(!*name || strlen(name) >= IFNAMSIZ)
		return -1;

	int fd = open("/dev/net/tun", O_RDWR);
	if(fd < 0)
		return -1;

	struct ifreq request = {0};
	request.ifr_flags = IFF_TAP | IFF_NO_PI;
	strcpy(request.ifr_name, name);

	if(ioctl(fd, TUNSETIFF, &request) < 0)
	{
		close(fd);
		return -1;
	}

	return fd;
}
#endif

static uint8_t load8__NIC_device(ZLX_EMU_Device_tag_t device, uint32_t address)
{
	ZLX_EMU__NIC_t *nic = device.p__device;

	switch(address)
	{
		case ZLX_EMU__NIC_status:
			return nic->status;
		case ZLX_EMU__NIC_rx_length:
			return (uint8_t)nic->rx_length;
		case ZLX_EMU__NIC_rx_length + 1:
			return (uint8_t)(nic->rx_length >> 8);
		case ZLX_EMU__NIC_tx_length:
			return (uint8_t)nic->tx_length;
		case ZLX_EMU__NIC_tx_length + 1:
			return (uint8_t)(nic->tx_length >> 8);
	}

	if(address >= ZLX_EMU__NIC_tx_buffer && address - ZLX_EMU__NIC_tx_buffer < ZLX_EMU__NIC_FRAME_SIZE)
		return nic->a__tx[address - ZLX_EMU__NIC_tx_buffer];

	if(address >= ZLX_EMU__NIC_rx_buffer && address - ZLX_EMU__NIC_rx_buffer < nic->rx_length)
		return nic->a__rx[address - ZLX_EMU__NIC_rx_buffer];

	return 0;
}

static bool store8__NIC_device(ZLX_EMU_Device_tag_t device, uint32_t address, uint8_t value)
{
	ZLX_EMU__NIC_t *nic = device.p__device;

	if(address == ZLX_EMU__NIC_command)
	{
		if(value & ZLX_EMU__NIC_clear_error)
			nic->status &= ~ZLX_EMU__NIC_error;

		if(value & ZLX_EMU__NIC_release_rx)
		{
			nic->status &= ~ZLX_EMU__NIC_rx_ready;
			nic->rx_length = 0;
		}

		if(value & ZLX_EMU__NIC_send)
		{
			if(!(nic->status & ZLX_EMU__NIC_link) || (nic->status & ZLX_EMU__NIC_tx_busy) ||
				nic->tx_length < 14 || nic->tx_length > ZLX_EMU__NIC_FRAME_SIZE)
			{
				nic->status |= ZLX_EMU__NIC_error;
				return false;
			}

			nic->status |= ZLX_EMU__NIC_tx_busy;
		}

		return true;
	}

	if(nic->status & ZLX_EMU__NIC_tx_busy)
		return false;

	if(address == ZLX_EMU__NIC_tx_length)
		nic->tx_length = (nic->tx_length & 0xff00) | value;
	else if(address == ZLX_EMU__NIC_tx_length + 1)
		nic->tx_length = (nic->tx_length & 0x00ff) | ((uint16_t)value << 8);
	else if(address >= ZLX_EMU__NIC_tx_buffer && address - ZLX_EMU__NIC_tx_buffer < ZLX_EMU__NIC_FRAME_SIZE)
		nic->a__tx[address - ZLX_EMU__NIC_tx_buffer] = value;
	else
		return false;

	return true;
}

static void update__NIC_device(ZLX_EMU_Device_tag_t device)
{
#ifndef _WIN32
	ZLX_EMU__NIC_t *nic = device.p__device;

	if(nic->fd < 0)
		return;

	if(nic->status & ZLX_EMU__NIC_tx_busy)
	{
		ssize_t size = write(nic->fd, nic->a__tx, nic->tx_length);

		if(size == nic->tx_length)
			nic->status &= ~ZLX_EMU__NIC_tx_busy;
		else if(size >= 0 || (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR))
		{
			nic->status &= ~ZLX_EMU__NIC_tx_busy;
			nic->status |= ZLX_EMU__NIC_error;
		}
	}

	if(!(nic->status & ZLX_EMU__NIC_rx_ready))
	{
		uint8_t a__frame[ZLX_EMU__NIC_FRAME_SIZE + 1];
		ssize_t size = read(nic->fd, a__frame, sizeof(a__frame));

		if(size >= 14 && size <= ZLX_EMU__NIC_FRAME_SIZE)
		{
			memcpy(nic->a__rx, a__frame, size);
			nic->rx_length = (uint16_t)size;
			nic->status |= ZLX_EMU__NIC_rx_ready;
		}
		else if(size >= 0 || (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR))
			nic->status |= ZLX_EMU__NIC_error;
	}
#else
	(void)device;
#endif
}

static void free__NIC_device(ZLX_EMU_Device_tag_t device)
{
	ZLX_EMU__NIC_t *nic = device.p__device;

#ifndef _WIN32
	if(nic->fd >= 0)
		close(nic->fd);
#endif

	free(nic);
}

ZLX_EMU_Device_t ZLX_EMU_init__NIC_device(const char *backend)
{
	ZLX_EMU__NIC_t *nic = calloc(1, sizeof(ZLX_EMU__NIC_t));
	if(!nic)
		MY_FAULT("failed to init nic");

	nic->fd = -1;

	if(backend && strcmp(backend, "none"))
	{
#ifndef _WIN32
		if(!strncmp(backend, "udp:", 4))
			nic->fd = open_udp__NIC(backend + 4);
#if defined(__linux__) && !defined(_WIN32)
		else if(!strncmp(backend, "tap:", 4))
			nic->fd = open_tap__NIC(backend + 4);
#endif
		if(nic->fd < 0)
			MY_FAULT("failed to open nic backend");

		int flags = fcntl(nic->fd, F_GETFL);
		if(flags < 0 || fcntl(nic->fd, F_SETFL, flags | O_NONBLOCK) < 0)
			MY_FAULT("failed to make nic nonblocking");

		nic->status = ZLX_EMU__NIC_link;
#else
		MY_FAULT("nic backend unsupported on this host");
#endif
	}

	ZLX_EMU_Device_t device =
	{
		.tag =
		{
			.type = ZLX_EMU_device_type_nic,
			.p__device = nic
		},
		.fn__load8 = load8__NIC_device,
		.fn__store8 = store8__NIC_device,
		.fn__update = update__NIC_device,
		.fn__free = free__NIC_device
	};

	return device;
}
