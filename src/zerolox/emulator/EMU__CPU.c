#include "EMU__CPU_internal.h"
#include <stdlib.h>

void ZLX_EMU_solve__CPU(ZLX_EMU__CPU_t *cpu, ZLX_EMU__CPU_output_t output, int instruction_size)
{

	if(output.use_destination == true)
	{
		if(output.use_destination_1 && output.use_destination_2 &&
		   output.destination_1 == output.destination_2 && output.destination_1 != ZLX_ISA_register_identifier_zero)
			MY_FAULT("cannot have w1 == w2");
		if(output.use_destination_1 && output.use_destination_3 &&
		   output.destination_1 == output.destination_3 && output.destination_1 != ZLX_ISA_register_identifier_zero)
			MY_FAULT("cannot have w3 == w1");
		if(output.use_destination_2 && output.use_destination_3 &&
		   output.destination_2 == output.destination_3 && output.destination_2 != ZLX_ISA_register_identifier_zero)
			MY_FAULT("cannot have w3 == w2");
		if (output.use_destination_4 && output.destination_4 != ZLX_ISA_register_identifier_zero &&
		    ((output.use_destination_1 && output.destination_4 == output.destination_1) ||
		     (output.use_destination_2 && output.destination_4 == output.destination_2) ||
		     (output.use_destination_3 && output.destination_4 == output.destination_3)))
			MY_FAULT("cannot have overlapping w4");

		if(output.use_destination_1 == true)
		{
			ZLX_EMU_set_regiser__CPU(cpu, output.destination_1, output.destination_1_data);
		}

		if(output.use_destination_2 == true)
		{
			ZLX_EMU_set_regiser__CPU(cpu, output.destination_2, output.destination_2_data);
		}
		if(output.use_destination_3 == true)
		{
			ZLX_EMU_set_regiser__CPU(cpu, output.destination_3, output.destination_3_data);
		}
		if (output.use_destination_4)
			ZLX_EMU_set_regiser__CPU(cpu, output.destination_4, output.destination_4_data);
	}

	if(output.pc_changed == true)
	{
		if(output.pc_set_or_add == false)
		{
			cpu->program_counter = output.pc_target;
		}
		else
		{
			cpu->program_counter = add_pc_saturated(cpu->program_counter, output.pc_displacement);
		}
	}
	else
	{
		cpu->program_counter = add_pc_saturated(cpu->program_counter, instruction_size * 2);
	}

}

ZLX_ISA_Instruction_t ZLX_EMU_decode_instruction(ZLX_EMU_Machine_t *machine)
{

	ZLX_EMU__CPU_t *cpu = machine->p__cpu;
	ZLX_ISA_Instruction_t instruction;
	ZLX_ISA_Parcel_t parcels[8];


	uint16_t first_parcel = ZLX_EMU_read_16_Memory(machine->p__memory, cpu->program_counter);
	parcels[0].parcel = first_parcel;

	/* Validate the architectural identity before fetching operand parcels.
	 * Unknown wire slots still follow the normal decoder fault path. */
	if (first_parcel & 1)
	{
		unsigned operation = first_parcel >> 11;
		if (operation < ZLX_ISA_minor_operation_count &&
			!ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_minor, operation))
		{
			MY_FAULT("could not decode: instruction not introduced in selected ISA");
		}
	}
	else
	{
		ZLX_ISA_major_operation_t operation = ZLX_ISA_major_decoder[first_parcel >> 11][(first_parcel >> 6) & 31];
		if (operation != ZLX_ISA_major_operation_invalid &&
			!ZLX_EMU_is_opcode_available__CPU(cpu, ZLX_ISA_instruction_type_major, operation))
		{
			MY_FAULT("could not decode: instruction not introduced in selected ISA");
		}
	}

	int count = 0;

	if (ZLX_ISA_decode_instruction(&instruction, parcels, &count, 0))
		return instruction;
	for (int i = 1; i < count && i < 8; ++i)
	{
		if (cpu->program_counter > ZLX_PC_MAX - 2u * i)
			MY_FAULT("instruction crosses the PC limit");
		parcels[i].parcel = ZLX_EMU_read_16_Memory(machine->p__memory, cpu->program_counter + 2u * i);
		if (ZLX_ISA_decode_instruction(&instruction, parcels, &count, i))
			return instruction;
	}
	MY_FAULT("could not decode instruction");
	return (ZLX_ISA_Instruction_t){0};

}

bool ZLX_EMU_is_opcode_available__CPU(const ZLX_EMU__CPU_t *_cpu,
	ZLX_ISA_instruction_type_t _type, unsigned _operation)
{
	return ZLX_ISA_get_opcode_version(_cpu->isa, _type, _operation).introduced != 0;
}

ZLX_EMU__CPU_t *ZLX_EMU_init__CPU(void)
{
	return ZLX_EMU_init_version__CPU(1, ZLX_ISA_mode_r32);
}

ZLX_EMU__CPU_t *ZLX_EMU_init_version__CPU(unsigned _generation, ZLX_ISA_mode_t _mode)
{
	ZLX_ISA_Version_t isa = ZLX_ISA_get_version(_generation, _mode);
	if (!isa.valid)
	{
		MY_FAULT("invalid processor generation or ISA mode");
	}
	if (_mode == ZLX_ISA_mode_r64)
	{
		MY_FAULT("R64 CPU backend not implemented");
	}

	ZLX_EMU__CPU_t *cpu = calloc(1, sizeof(ZLX_EMU__CPU_t));
	if(!cpu)
		MY_FAULT("cpu failed to malloc");
	cpu->isa = isa;
	cpu->program_counter = 0;
	for(int i = 0; i < 32; ++i)
	{
		cpu->a__registers[i] = 0;
	}
	return cpu;
}


void ZLX_EMU_free__CPU(ZLX_EMU__CPU_t *cpu)
{
	free(cpu);
}


uint32_t ZLX_EMU_get_pc__CPU(ZLX_EMU__CPU_t *cpu)
{
	return cpu->program_counter;
}


uint32_t ZLX_EMU_get_register__CPU(ZLX_EMU__CPU_t *cpu, uint8_t id)
{
	if(id >= 32)
	{
		MY_FAULT("id must be less than 32");
	}
	if(id == 0)
	{
		return 0;
	}
	else
	{
		uint32_t value = cpu->a__registers[id];
		return value;
	}
}



void ZLX_EMU_set_regiser__CPU(ZLX_EMU__CPU_t *cpu, uint8_t id, uint32_t value)
{
	if(id >= 32)
	{
		MY_FAULT("id must be less than 32");
	}
	if(id == 0)
	{
		cpu->a__registers[0] = 0;
	}
	else
	{
		cpu->a__registers[id] = value;
	}

}




