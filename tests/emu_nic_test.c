#include "EMU_Machine.h"
#include "EMU__NIC.h"
#include "EMU_Display.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>

#ifndef _WIN32
#include <sys/socket.h>
#include <netinet/in.h>
#include <sys/time.h>
#include <unistd.h>

static int bind_local(uint16_t *port)
{
	int fd = socket(AF_INET, SOCK_DGRAM, 0);
	assert(fd >= 0);

	struct sockaddr_in address = {0};
	address.sin_family = AF_INET;
	address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	assert(bind(fd, (struct sockaddr *)&address, sizeof(address)) == 0);

	socklen_t size = sizeof(address);
	assert(getsockname(fd, (struct sockaddr *)&address, &size) == 0);
	*port = ntohs(address.sin_port);
	return fd;
}
#endif

int main(void)
{
	ZLX_EMU_Machine_t *machine = ZLX_EMU_init_Machine();
	assert(ZLX_EMU_store32_bus_Machine(machine, 0x100, UINT32_C(0x44332211)));
	assert(ZLX_EMU_load32_bus_Machine(machine, 0x100) == UINT32_C(0x44332211));
	assert(ZLX_EMU_load8_bus_Machine(machine, 0x100) == 0x11);
	assert(!ZLX_EMU_store32_bus_Machine(machine, ZLX_MACHINE_DEFAULT_MEMORY_ALLOC - 2, 0));
	assert(ZLX_EMU_load8_bus_Machine(machine, ZLX_EMU__NIC_BASE + ZLX_EMU__NIC_status) == 0);
	assert(!ZLX_EMU_store8_bus_Machine(machine, ZLX_EMU__NIC_BASE + ZLX_EMU__NIC_command, ZLX_EMU__NIC_send));
	assert(ZLX_EMU_load8_bus_Machine(machine, ZLX_EMU__NIC_BASE + ZLX_EMU__NIC_status) == ZLX_EMU__NIC_error);
	assert(ZLX_EMU_load8_bus_Machine(machine, ZLX_EMU_DISPLAY_BASE + ZLX_EMU_display_status) == 1);
	uint32_t offset;
	ZLX_EMU_Device_t *display = ZLX_EMU_find_Device_table(machine->p__device_table, ZLX_EMU_DISPLAY_BASE, 1, &offset);
	assert(display && display->tag.type == ZLX_EMU_device_type_display && offset == 0);

	FILE *output = tmpfile();
	assert(output);
	ZLX_EMU_Device_t test_display = ZLX_EMU_init_Display_device(output);
	assert(test_display.fn__store8(test_display.tag, ZLX_EMU_display_data, 'Z'));
	assert(test_display.fn__store8(test_display.tag, ZLX_EMU_display_data, '\n'));
	assert(!test_display.fn__store8(test_display.tag, ZLX_EMU_display_status, 0));
	assert(fseek(output, 0, SEEK_SET) == 0);
	assert(fgetc(output) == 'Z' && fgetc(output) == '\n');
	fclose(output);

	ZLX_EMU_free_Machine(machine);

#ifndef _WIN32
	uint16_t local_port;
	uint16_t peer_port;
	int reserved = bind_local(&local_port);
	int peer_fd = bind_local(&peer_port);
	close(reserved);

	char backend[32];
	snprintf(backend, sizeof(backend), "udp:%u:%u", local_port, peer_port);
	machine = ZLX_EMU_init_nic_Machine(backend);
	uint32_t base = ZLX_EMU__NIC_BASE;
	assert(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) == ZLX_EMU__NIC_link);

	struct sockaddr_in address = {0};
	address.sin_family = AF_INET;
	address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	address.sin_port = htons(local_port);
	assert(connect(peer_fd, (struct sockaddr *)&address, sizeof(address)) == 0);

	struct timeval timeout = {.tv_sec = 1};
	assert(setsockopt(peer_fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout)) == 0);

	uint8_t a__frame[60] = {0x02, 0, 0, 0, 0, 1, 0x02, 0, 0, 0, 0, 2, 0x88, 0xb5};
	for(uint32_t i = 14; i < sizeof(a__frame); ++i)
		a__frame[i] = (uint8_t)i;

	assert(ZLX_EMU_store16_bus_Machine(machine, base + ZLX_EMU__NIC_tx_length, sizeof(a__frame)));
	for(uint32_t i = 0; i < sizeof(a__frame); ++i)
		assert(ZLX_EMU_store8_bus_Machine(machine, base + ZLX_EMU__NIC_tx_buffer + i, a__frame[i]));

	assert(ZLX_EMU_store8_bus_Machine(machine, base + ZLX_EMU__NIC_command, ZLX_EMU__NIC_send));
	assert(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) & ZLX_EMU__NIC_tx_busy);
	// A compact INC instruction also checks actual instruction fetching through RAM.
	char a__image[2] = {2, 0};
	ZLX_EMU_load_image_Machine(machine, a__image, sizeof(a__image));
	ZLX_EMU_step_Machine(machine);
	assert(ZLX_EMU_get_pc__CPU(machine->p__cpu) == 2);
	assert(!(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) & ZLX_EMU__NIC_tx_busy));

	uint8_t a__received[60];
	assert(recv(peer_fd, a__received, sizeof(a__received), 0) == sizeof(a__received));
	assert(!memcmp(a__frame, a__received, sizeof(a__frame)));

	// Send an Ethernet frame in the opposite direction and read it through MMIO.
	a__frame[14] = 0x55;
	assert(send(peer_fd, a__frame, sizeof(a__frame), 0) == sizeof(a__frame));
	for(uint32_t i = 0; i < 10000; ++i)
	{
		ZLX_EMU_update_Device_table(machine->p__device_table);
		if(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) & ZLX_EMU__NIC_rx_ready)
			break;
	}
	assert(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) & ZLX_EMU__NIC_rx_ready);
	assert(ZLX_EMU_load16_bus_Machine(machine, base + ZLX_EMU__NIC_rx_length) == sizeof(a__frame));
	for(uint32_t i = 0; i < sizeof(a__frame); ++i)
		assert(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_rx_buffer + i) == a__frame[i]);

	assert(ZLX_EMU_store8_bus_Machine(machine, base + ZLX_EMU__NIC_command, ZLX_EMU__NIC_release_rx));
	assert(!(ZLX_EMU_load8_bus_Machine(machine, base + ZLX_EMU__NIC_status) & ZLX_EMU__NIC_rx_ready));
	assert(ZLX_EMU_load16_bus_Machine(machine, base + ZLX_EMU__NIC_rx_length) == 0);
	close(peer_fd);
	ZLX_EMU_free_Machine(machine);
#endif

	puts("RAM bus, display and NIC tests passed");
	return 0;
}
