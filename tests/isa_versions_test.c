#include <assert.h>
#include "isa/ISA_versions.h"

int main(void)
{
	for (unsigned generation = 0; generation <= 12; ++generation)
	{
		ZLX_ISA_version_t r32 = ZLX_ISA_get_version(generation, ZLX_ISA_mode_r32);
		ZLX_ISA_version_t r64 = ZLX_ISA_get_version(generation, ZLX_ISA_mode_r64);
		assert(r32.valid == (generation >= 1));
		assert(r64.valid == (generation >= 9));
		assert(r32.generation == generation && r32.mode == ZLX_ISA_mode_r32);
		assert(r64.generation == generation && r64.mode == ZLX_ISA_mode_r64);

		ZLX_ISA_opcode_version_t add = ZLX_ISA_get_opcode_version(r32,
			ZLX_ISA_instruction_type_major, ZLX_ISA_major_operation_add);
		assert(add.introduced == (generation >= 1 ? 1u : 0u));
		assert(!add.modified);

		ZLX_ISA_opcode_version_t mvw = ZLX_ISA_get_opcode_version(r32,
			ZLX_ISA_instruction_type_minor, ZLX_ISA_minor_operation_mvw);
		assert(mvw.introduced == (generation >= 3 ? 3u : 0u));
		assert(!mvw.modified);

		/* R64's official opcode history is not populated yet. */
		add = ZLX_ISA_get_opcode_version(r64,
			ZLX_ISA_instruction_type_major, ZLX_ISA_major_operation_add);
		assert(!add.introduced && !add.modified);
	}
	assert(!ZLX_ISA_get_version(9, (ZLX_ISA_mode_t)2).valid);
	ZLX_ISA_version_t r32 = ZLX_ISA_get_version(9, ZLX_ISA_mode_r32);
	assert(!ZLX_ISA_get_opcode_version(r32, ZLX_ISA_instruction_type_major,
		ZLX_ISA_major_operation_invalid).introduced);
	assert(!ZLX_ISA_get_opcode_version(r32, ZLX_ISA_instruction_type_major,
		ZLX_ISA_major_operation_count).introduced);
	assert(!ZLX_ISA_get_opcode_version(r32, ZLX_ISA_instruction_type_minor,
		ZLX_ISA_minor_operation_count).introduced);
	return 0;
}
