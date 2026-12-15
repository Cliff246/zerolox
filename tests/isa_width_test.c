#include <assert.h>
#include <stdint.h>
#include "isa/ISA_zerolox.h"

int main(void)
{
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
	/* Each family declares a fixed fetch length, including its vacant slots. */
	const uint8_t widths[32] = {1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1, 2, 3};
	for (unsigned word = 0; word <= UINT16_MAX; ++word)
	{
		unsigned group = word >> 11;
		unsigned field = (word >> 6) & 31;
		unsigned width = 0;
		bool legal = false;
		ZLX_ISA_major_operation_t expected = ZLX_ISA_major_operation_invalid;
		if (word & 1)
		{
			width = 1;
			legal = group <= ZLX_ISA_minor_operation_bineqc_update ||
			        group == ZLX_ISA_minor_operation_bcall10 ||
			        group == ZLX_ISA_minor_operation_blink10 ||
			        (group >= ZLX_ISA_minor_operation_mv01 && group <= ZLX_ISA_minor_operation_icy);
		}
		else
		{
			width = widths[group];
			expected = ZLX_ISA_major_decoder[group][field];
			legal = expected != ZLX_ISA_major_operation_invalid;
			if (group < 7)
				assert(expected == bases[group] + field);
			if (legal)
			{
				ZLX_ISA_major_encoding_t encoding = ZLX_ISA_major_encoding[expected];
				assert(encoding.valid && encoding.family == group && encoding.index == field);
				assert(ZLX_ISA_Major_operation_size[ZLX_ISA_Major_operation_formats[expected]] == width);
			}
		}

		ZLX_ISA_Parcel_t parcels[8] = {{(uint16_t)word}};
		ZLX_ISA_Instruction_t instruction;
		int count = 0;
		assert(ZLX_ISA_parcel_count(word) == width);
		bool complete = ZLX_ISA_decode_instruction(&instruction, parcels, &count, 0);
		assert(count == (legal ? (int)width : 0));
		assert(complete == (legal && width == 1));
		for (int position = 1; position < count; ++position)
		{
			complete = ZLX_ISA_decode_instruction(&instruction, parcels, &count, position);
			assert(complete == (position + 1 == (int)width));
		}
		if (legal)
		{
			assert(instruction.size == width);
			if (!(word & 1))
			{
				assert(instruction.u__major.operation == expected);
				if (group < 7)
				{
					assert(instruction.u__major.u__format_55.a5 == field + 1);
					assert(instruction.u__major.u__format_55.b5 == ((word >> 1) & 31));
				}
			}
		}
	}
	/* Every allocated operation has exactly one reversible wire address. */
	unsigned allocated = 0;
	for (unsigned op = 0; op < ZLX_ISA_major_operation_count; ++op)
	{
		ZLX_ISA_major_encoding_t encoding = ZLX_ISA_major_encoding[op];
		if (!encoding.valid)
		{
			assert(op == ZLX_ISA_major_operation_invalid ||
			       op == ZLX_ISA_major_operation_reserved_ret);
			continue;
		}
		assert(encoding.family < 32 && encoding.index < 32);
		assert(ZLX_ISA_major_decoder[encoding.family][encoding.index] == op);
		++allocated;
	}
	assert(allocated == 280);
	/* Golden wire assignments, independent of enum ID values. */
	assert(ZLX_ISA_major_decoder[7][0] == ZLX_ISA_major_operation_push8);
	assert(ZLX_ISA_major_decoder[9][0] == ZLX_ISA_major_operation_ld);
	assert(ZLX_ISA_major_decoder[10][0] == ZLX_ISA_major_operation_extb);
	assert(ZLX_ISA_major_decoder[13][0] == ZLX_ISA_major_operation_get32);
	assert(ZLX_ISA_major_decoder[7][31] == ZLX_ISA_major_operation_invalid);
	return 0;
}
