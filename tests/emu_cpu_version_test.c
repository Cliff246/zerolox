#include <assert.h>
#include <string.h>
#include "EMU_Machine.h"

int main(int _argc, char *_argv[])
{
	if (_argc == 2)
	{
		if (strcmp(_argv[1], "early_r64") == 0)
		{
			ZLX_EMU_init_version_Machine(8, ZLX_ISA_mode_r64);
		}
		else if (strcmp(_argv[1], "unimplemented_r64") == 0)
		{
			ZLX_EMU_init_version_Machine(9, ZLX_ISA_mode_r64);
		}
		else if (strcmp(_argv[1], "early_w") == 0 || strcmp(_argv[1], "unimplemented_w") == 0)
		{
			unsigned generation = strcmp(_argv[1], "early_w") == 0 ? 1 : 3;
			ZLX_EMU_Machine_t *machine = ZLX_EMU_init_version_Machine(generation, ZLX_ISA_mode_r32);
			ZLX_EMU_write_16_Memory(machine->p__memory, 0, (ZLX_ISA_minor_operation_mvw << 11) | 1);
			ZLX_EMU_step_Machine(machine);
		}
		else if (strcmp(_argv[1], "direct_minor") == 0)
		{
			ZLX_EMU_Machine_t *machine = ZLX_EMU_init_Machine();
			ZLX_ISA_Minor_t minor = {.operation = ZLX_ISA_minor_operation_mvw};
			ZLX_EMU_minor_execution(machine, minor);
		}
		else if (strcmp(_argv[1], "direct_major") == 0)
		{
			/* Even direct dispatch must refuse opcodes without an introduction. */
			ZLX_EMU_Machine_t *machine = ZLX_EMU_init_Machine();
			ZLX_ISA_Major_t major = {.operation = ZLX_ISA_major_operation_reserved_ret};
			ZLX_EMU_major_execution(machine, major);
		}
		return 0;
	}

	for (unsigned generation = 1; generation <= 10; ++generation)
	{
		ZLX_EMU_Machine_t *machine = ZLX_EMU_init_version_Machine(generation, ZLX_ISA_mode_r32);
		ZLX_EMU__CPU_t *cpu = machine->p__cpu;
		assert(cpu->isa.valid && cpu->isa.generation == generation && cpu->isa.mode == ZLX_ISA_mode_r32);
		assert(ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_major, ZLX_ISA_major_operation_inc_1));
		assert(ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_minor, ZLX_ISA_minor_operation_mv));
		assert(ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_minor, ZLX_ISA_minor_operation_mvw) == (generation >= 3));
		assert(!ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_major, ZLX_ISA_major_operation_invalid));
		/* inc r1, 1 followed by mv r2, r1. */
		ZLX_EMU_write_16_Memory(machine->p__memory, 0, 1 << 1);
		ZLX_EMU_write_16_Memory(machine->p__memory, 2, (2 << 6) | (1 << 1) | 1);
		ZLX_EMU_step_Machine(machine);
		ZLX_EMU_step_Machine(machine);
		assert(ZLX_EMU_get_pc__CPU(cpu) == 4);
		assert(ZLX_EMU_get_register__CPU(cpu, 1) == 1);
		assert(ZLX_EMU_get_register__CPU(cpu, 2) == 1);
		ZLX_EMU_free_Machine(machine);
	}
	return 0;
}
