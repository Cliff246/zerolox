#ifndef __ZLX_EMU_MACHINE_HEADER__
#define __ZLX_EMU_MACHINE_HEADER__

#include "EMU_Device.h"
#include "EMU__CPU.h"
#include "EMU_Memory.h"

#include <stdint.h>
#include <stdbool.h>

#define ZLX_MACHINE_DEFAULT_MEMORY_ALLOC 1024 * 1024


//this machine is hard coded for simplicity,
typedef struct ZLX_EMU_Machine
{


	ZLX_EMU__CPU_t *p__cpu;
	ZLX_EMU_Device_table_t *p__device_table;
	uint32_t memory_id;
}ZLX_EMU_Machine_t;

ZLX_EMU_Machine_t *ZLX_EMU_init_Machine(void);
ZLX_EMU_Machine_t *ZLX_EMU_init_nic_Machine(const char *backend);

//loads a binary image into the machine
void ZLX_EMU_load_image_Machine(ZLX_EMU_Machine_t *machine, char *_image, uint64_t _size);

void ZLX_EMU_step_Machine(ZLX_EMU_Machine_t *machine);

void ZLX_EMU_free_Machine(ZLX_EMU_Machine_t *machine);
ZLX_EMU_Memory_t *ZLX_EMU_get_memory_Machine(ZLX_EMU_Machine_t *machine);
//non latent memory,(will need courtine based latency later)
uint8_t ZLX_EMU_load8_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address);
uint16_t ZLX_EMU_load16_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address);
uint32_t ZLX_EMU_load32_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address);

bool ZLX_EMU_store8_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint8_t value);
bool ZLX_EMU_store16_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint16_t value);
bool ZLX_EMU_store32_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint32_t value);

#endif

