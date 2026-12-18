#include "EMU_Machine.h"
#include "EMU_Memory.h"
#include "EMU__CPU.h"
#include "EMU_Device.h"
#include "EMU__NIC.h"
#include "EMU_Display.h"
#include <stdlib.h>
#include <MY_commons.h>





ZLX_EMU_Machine_t *ZLX_EMU_init_Machine(void)
{
	return ZLX_EMU_init_nic_Machine(NULL);
}

ZLX_EMU_Machine_t *ZLX_EMU_init_nic_Machine(const char *backend)
{
	ZLX_EMU_Machine_t *machine = malloc(sizeof(ZLX_EMU_Machine_t));
	if(!machine)
		MY_FAULT("malloc failed");



	ZLX_EMU__CPU_t *cpu = ZLX_EMU_init__CPU();
	if(!cpu)
		MY_FAULT("cpu could not be allocated");
	machine->p__cpu = cpu;


	machine->p__device_table = ZLX_EMU_init_Device_table();

	machine->memory_id = ZLX_EMU_add_Device_table(machine->p__device_table, ZLX_EMU_init_Memory_device(ZLX_MACHINE_DEFAULT_MEMORY_ALLOC));

	if(machine->memory_id == UINT32_MAX)
		MY_FAULT("failed to register memory");

	ZLX_EMU_Device_page_t memory_page =
	{
		.address_start = 0,
		.address_stop = ZLX_MACHINE_DEFAULT_MEMORY_ALLOC - 1,
		.id = machine->memory_id
	};

	if(!ZLX_EMU_map_Device_table(machine->p__device_table, memory_page))
		MY_FAULT("failed to map memory");

	uint32_t nic_id = ZLX_EMU_add_Device_table(machine->p__device_table, ZLX_EMU_init__NIC_device(backend));
	if(nic_id == UINT32_MAX)
		MY_FAULT("failed to register nic");

	ZLX_EMU_Device_page_t nic_page =
	{
		.address_start = ZLX_EMU__NIC_BASE,
		.address_stop = ZLX_EMU__NIC_BASE + ZLX_EMU__NIC_SIZE - 1,
		.id = nic_id
	};

	if(!ZLX_EMU_map_Device_table(machine->p__device_table, nic_page))
		MY_FAULT("failed to map nic");

	uint32_t display_id = ZLX_EMU_add_Device_table(machine->p__device_table, ZLX_EMU_init_Display_device(stderr));
	if(display_id == UINT32_MAX)
		MY_FAULT("failed to register display");

	ZLX_EMU_Device_page_t display_page =
	{
		.address_start = ZLX_EMU_DISPLAY_BASE,
		.address_stop = ZLX_EMU_DISPLAY_BASE + ZLX_EMU_DISPLAY_SIZE - 1,
		.id = display_id
	};

	if(!ZLX_EMU_map_Device_table(machine->p__device_table, display_page))
		MY_FAULT("failed to map display");

	return machine;
}

ZLX_EMU_Memory_t *ZLX_EMU_get_memory_Machine(ZLX_EMU_Machine_t *machine)
{
	return machine->p__device_table->pa__devices[machine->memory_id].tag.p__device;
}

void ZLX_EMU_load_image_Machine(ZLX_EMU_Machine_t *_machine, char *_image, uint64_t _size)
{
	ZLX_EMU_Memory_t *memory = ZLX_EMU_get_memory_Machine(_machine);
	ZLX_EMU_set_Memory(memory, _image, _size);
}

void ZLX_EMU_step_Machine(ZLX_EMU_Machine_t *_machine)
{
	ZLX_EMU__CPU_t *cpu = _machine->p__cpu;



	ZLX_ISA_Instruction_t instruction =	ZLX_EMU_decode_instruction(_machine);

	ZLX_EMU__CPU_output_t output;
	if(instruction.type == ZLX_ISA_instruction_type_major)
	{
		output = ZLX_EMU_major_execution(_machine, instruction.u__major);
	}
	else if(instruction.type == ZLX_ISA_instruction_type_minor)
	{

		output = ZLX_EMU_minor_execution(_machine, instruction.u__minor);
	}
	ZLX_EMU_solve__CPU(cpu, output, instruction.size);
	ZLX_EMU_update_Device_table(_machine->p__device_table);
}


void ZLX_EMU_free_Machine(ZLX_EMU_Machine_t *_machine)
{
	ZLX_EMU_free__CPU(_machine->p__cpu);
	ZLX_EMU_free_Device_table(_machine->p__device_table);
	free(_machine);
}

static uint32_t ZLX_EMU_load_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint32_t size)
{
	if(size != 1 && size != 2 && size != 4)
		MY_FAULT("invalid bus width");
	uint32_t offset;
	ZLX_EMU_Device_t *device = ZLX_EMU_find_Device_table(machine->p__device_table, address, size, &offset);

	if(!device || !device->fn__load8)
		MY_FAULT("invalid bus load");

	uint32_t value = 0;

	for(uint32_t i = 0; i < size; ++i)
		value |= (uint32_t)device->fn__load8(device->tag, offset + i) << (i * 8);

	return value;
}

static bool ZLX_EMU_store_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint32_t size, uint32_t value)
{
	uint32_t offset;
	ZLX_EMU_Device_t *device = ZLX_EMU_find_Device_table(machine->p__device_table, address, size, &offset);

	if(!device || !device->fn__store8)
		return false;

	for(uint32_t i = 0; i < size; ++i)
	{
		if(!device->fn__store8(device->tag, offset + i, (uint8_t)(value >> (i * 8))))
			return false;
	}

	return true;
}

uint8_t ZLX_EMU_load8_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address)
{
	return (uint8_t)ZLX_EMU_load_bus_Machine(machine, address, 1);
}

uint16_t ZLX_EMU_load16_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address)
{
	return (uint16_t)ZLX_EMU_load_bus_Machine(machine, address, 2);
}

uint32_t ZLX_EMU_load32_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address)
{
	return ZLX_EMU_load_bus_Machine(machine, address, 4);
}

bool ZLX_EMU_store8_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint8_t value)
{
	return ZLX_EMU_store_bus_Machine(machine, address, 1, value);
}

bool ZLX_EMU_store16_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint16_t value)
{
	return ZLX_EMU_store_bus_Machine(machine, address, 2, value);
}

bool ZLX_EMU_store32_bus_Machine(ZLX_EMU_Machine_t *machine, uint32_t address, uint32_t value)
{
	return ZLX_EMU_store_bus_Machine(machine, address, 4, value);
}

