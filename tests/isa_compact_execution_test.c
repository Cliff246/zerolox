#include <assert.h>
#include <stdint.h>
#include "EMU_Machine.h"

int main(void)
{
	ZLX_EMU__CPU_t cpu = {.isa = ZLX_ISA_get_version(1, ZLX_ISA_mode_r32)};
	ZLX_EMU_Machine_t machine = {.p__cpu = &cpu};
	const uint32_t input = UINT32_C(0x87654321);
	const ZLX_ISA_major_operation_t bases[] =
	{
		ZLX_ISA_major_operation_inc_1,
		ZLX_ISA_major_operation_dec_1,
		ZLX_ISA_major_operation_shl_1,
		ZLX_ISA_major_operation_shr_1,
		ZLX_ISA_major_operation_sha_1,
		ZLX_ISA_major_operation_get5p_1,
		ZLX_ISA_major_operation_get5n_1,
	};
	for (unsigned family = 0; family < 7; ++family)
	{
		for (unsigned n = 1; n <= 32; ++n)
		{
			for (unsigned reg = 0; reg < 32; ++reg)
			{
				uint16_t word = (family << 11) | ((n - 1) << 6) | (reg << 1);
				ZLX_ISA_Parcel_t parcels[8] = {{word}};
				ZLX_ISA_Instruction_t instruction;
				int count = 0;
				assert(ZLX_ISA_decode_instruction(&instruction, parcels, &count, 0));
				assert(instruction.u__major.operation == bases[family] + n - 1);
				cpu.program_counter = 0;
				ZLX_EMU_set_regiser__CPU(&cpu, reg, input);
				uint32_t expected;
				switch (family)
				{
					case 0: expected = input + n; break;
					case 1: expected = input - n; break;
					case 2: expected = n == 32 ? 0 : input << n; break;
					case 3: expected = n == 32 ? 0 : input >> n; break;
					case 4: expected = n == 32 ? UINT32_MAX : (uint32_t)((int32_t)input >> n); break;
					case 5: expected = n; break;
					default: expected = 0u - n; break;
				}
				ZLX_EMU__CPU_output_t output = ZLX_EMU_major_execution(&machine, instruction.u__major);
				ZLX_EMU_solve__CPU(&cpu, output, count);
				assert(ZLX_EMU_get_register__CPU(&cpu, reg) == (reg ? expected : 0));
				assert(cpu.program_counter == 2);
			}
		}
	}
	return 0;
}
