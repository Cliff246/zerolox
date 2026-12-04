#include "EMU_Machine.h"
#include "EMU_Memory.h"
#include "EMU__CPU.h"
#include <stdlib.h>
#include <string.h>
#include <MY_commons.h>





ZLX_EMU_Machine_t *ZLX_EMU_init_Machine()
{
	ZLX_EMU_Machine_t *machine = malloc(sizeof(ZLX_EMU_Machine_t));
	if(!machine)
		MY_FAULT("malloc failed");

	ZLX_EMU_Memory_t *memory = ZLX_EMU_init_Memory(ZLX_MACHINE_DEFAULT_MEMORY_ALLOC);
	if(!memory)
		MY_FAULT("memory could not be allocated");

	machine->p__memory = memory;

	ZLX_EMU__CPU_t *cpu = ZLX_EMU_init__CPU();
	if(!cpu)
		MY_FAULT("cpu could not be allocated");
	machine->p__cpu = cpu;
	machine->r32_mappings = NULL;
	machine->r32_mapping_count = 0;


	return machine;
}


void ZLX_EMU_load_image_Machine(ZLX_EMU_Machine_t *_machine, char *_image, uint64_t _size)
{
	ZLX_EMU_set_Memory(_machine->p__memory, _image, _size);
}

void ZLX_EMU_step_Machine(ZLX_EMU_Machine_t *_machine)
{
	ZLX_EMU__CPU_t *cpu = _machine->p__cpu;
	ZLX_EMU_Machine_t active = *_machine;
	ZLX_EMU_Memory_t view = *_machine->p__memory;
	if (cpu->r32_mode)
	{
		view.r32_mappings = _machine->r32_mappings;
		view.r32_mapping_count = _machine->r32_mapping_count;
		active.p__memory = &view;
	}
	ZLX_ISA_Instruction_t instruction = ZLX_EMU_decode_instruction(&active);

	ZLX_EMU__CPU_output_t output;
	if(instruction.type == ZLX_ISA_instruction_type_major)
	{
		output = ZLX_EMU_major_execution(&active, instruction.u__major);
	}
	else if(instruction.type == ZLX_ISA_instruction_type_minor)
	{

		output = ZLX_EMU_minor_execution(&active, instruction.u__minor);
	}
	ZLX_EMU_solve__CPU(cpu, output, instruction.size);
	if (!cpu->r32_mode && _machine->r32_mappings)
	{
		free(_machine->r32_mappings);
		_machine->r32_mappings = NULL;
		_machine->r32_mapping_count = 0;
	}
}

static bool overlaps(uint64_t start, uint64_t size, uint64_t other, uint64_t other_size)
{
	return start <= other ? other - start < size : start - other < other_size;
}

static bool valid_r32_mappings(const ZLX_EMU_Memory_t *memory,
                               const ZLX_EMU_R32Mapping_t *mappings, size_t count)
{
	const unsigned valid = ZLX_EMU_READ | ZLX_EMU_WRITE | ZLX_EMU_EXECUTE;
	const unsigned write_execute = ZLX_EMU_WRITE | ZLX_EMU_EXECUTE;
	for (size_t i = 0; i < count; ++i)
	{
		const ZLX_EMU_R32Mapping_t *map = &mappings[i];
		if (!map->size || map->size > (UINT64_C(1) << 32) - map->address ||
		    !map->permissions || (map->permissions & ~valid) ||
		    (map->permissions & write_execute) == write_execute ||
		    !ZLX_EMU_can_access_Memory(memory, map->backing_address, map->size, 0))
			return false;

		for (size_t j = 0; j < i; ++j)
		{
			const ZLX_EMU_R32Mapping_t *other = &mappings[j];
			if (overlaps(map->address, map->size, other->address, other->size) ||
			    (((map->permissions | other->permissions) & write_execute) == write_execute &&
			     overlaps(map->backing_address, map->size, other->backing_address, other->size)))
				return false;
		}
	}
	return true;
}

bool ZLX_EMU_enter_r32_Machine(ZLX_EMU_Machine_t *machine, uint32_t entry,
                             uint64_t continuation, const ZLX_EMU_R32Mapping_t *mappings,
                             size_t mapping_count)
{
	ZLX_EMU__CPU_t *cpu = machine->p__cpu;
	if (cpu->r32_mode || !mappings || !mapping_count ||
	    mapping_count > SIZE_MAX / sizeof(*mappings) || (entry & 1) || (continuation & 1) ||
	    !ZLX_EMU_can_access_Memory(machine->p__memory, continuation, 2, ZLX_EMU_EXECUTE) ||
	    !valid_r32_mappings(machine->p__memory, mappings, mapping_count))
		return false;

	ZLX_EMU_Memory_t view = *machine->p__memory;
	view.r32_mappings = mappings;
	view.r32_mapping_count = mapping_count;
	const uint32_t sp = (uint32_t)ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer) - 4u;
	if (!ZLX_EMU_can_access_Memory(&view, entry, 2, ZLX_EMU_EXECUTE) ||
	    !ZLX_EMU_can_access_Memory(&view, sp, 4, ZLX_EMU_WRITE))
		return false;

	ZLX_EMU_R32Mapping_t *copy = malloc(mapping_count * sizeof(*copy));
	if (!copy)
		return false;
	memcpy(copy, mappings, mapping_count * sizeof(*copy));

	const uint32_t old_link = (uint32_t)ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_return_pointer);
	ZLX_EMU_write_32_Memory(&view, sp, old_link);
	machine->r32_mappings = copy;
	machine->r32_mapping_count = mapping_count;
	cpu->r64_continuation = continuation;
	cpu->r32_mode = true;
	cpu->program_counter = entry;
	for (uint8_t reg = 1; reg < 32; ++reg)
		ZLX_EMU_set_regiser__CPU(cpu, reg, cpu->a__registers[reg]);
	ZLX_EMU_set_regiser__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer, sp);
	ZLX_EMU_set_regiser__CPU(cpu, ZLX_ISA_register_identifier_return_pointer, (uint32_t)continuation | 1u);
	return true;
}

bool ZLX_EMU_is_r32_Machine(const ZLX_EMU_Machine_t *machine)
{
	return machine->p__cpu->r32_mode;
}

void ZLX_EMU_free_Machine(ZLX_EMU_Machine_t *_machine)
{
	free(_machine->r32_mappings);
	ZLX_EMU_free_Memory(_machine->p__memory);
	ZLX_EMU_free__CPU(_machine->p__cpu);
	free(_machine);
}


