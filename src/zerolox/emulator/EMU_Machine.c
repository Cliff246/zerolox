#include "EMU_Machine.h"
#include "EMU_Memory.h"
#include "EMU__CPU.h"
#include <stdlib.h>
#include <MY_commons.h>





ZLX_EMU_Machine_t *ZLX_EMU_init_Machine(void)
{
	return ZLX_EMU_init_version_Machine(1, ZLX_ISA_mode_r32);
}

ZLX_EMU_Machine_t *ZLX_EMU_init_version_Machine(unsigned _generation, ZLX_ISA_mode_t _mode)
{
	ZLX_EMU_Machine_t *machine = malloc(sizeof(ZLX_EMU_Machine_t));
	if(!machine)
		MY_FAULT("malloc failed");

	ZLX_EMU_Memory_t *memory = ZLX_EMU_init_Memory(ZLX_MACHINE_DEFAULT_MEMORY_ALLOC);
	if(!memory)
		MY_FAULT("memory could not be allocated");

	machine->p__memory = memory;

	ZLX_EMU__CPU_t *cpu = ZLX_EMU_init_version__CPU(_generation, _mode);
	if(!cpu)
		MY_FAULT("cpu could not be allocated");
	machine->p__cpu = cpu;


	return machine;
}


void ZLX_EMU_load_image_Machine(ZLX_EMU_Machine_t *_machine, char *_image, uint64_t _size)
{
	ZLX_EMU_set_Memory(_machine->p__memory, _image, _size);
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
}


void ZLX_EMU_free_Machine(ZLX_EMU_Machine_t *_machine)
{
	ZLX_EMU_free_Memory(_machine->p__memory);
	ZLX_EMU_free__CPU(_machine->p__cpu);
	free(_machine);
}



