#include "ISA_versions.h"

/* Official R32 introductions; these are not development revisions. */
const ZLX_ISA_zerolox_version_t ZLX_ISA_major_instruction_introduction[ZLX_ISA_major_operation_count] =
{
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_inc, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_dec, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shl, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shr, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_sha, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5p, ZLX_ISA_zerolox_version_1)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5n, ZLX_ISA_zerolox_version_1)

	[ZLX_ISA_major_operation_ld] =  ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_st] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_push8] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_push16] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_push32] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_push3] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_pop3] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_pop8] =ZLX_ISA_zerolox_version_1 ,
	[ZLX_ISA_major_operation_pop16] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_pop32] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_bcall21] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_blink21] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_b21] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_addpc] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_get16] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_get32] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_addi] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_bneq] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_beq] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_blt] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_bge] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_bltu] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_bgeu] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_j] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_jlink] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_jcall] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_jret] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_add] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_sub] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shll] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shrl] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shra] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_xor] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_or] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_and] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_andn] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_clt] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_cge] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_cltu] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_cgeu] =ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_ceq] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_cneq] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shlli] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shrli] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_shrai] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_xori] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_andi] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_ori] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_extb] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_sext] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_anda] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_xora] =ZLX_ISA_zerolox_version_1 ,
	[ZLX_ISA_major_operation_ora] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_aand] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_axor] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_major_operation_aor] = ZLX_ISA_zerolox_version_1,
};

const ZLX_ISA_zerolox_version_t ZLX_ISA_minor_instruction_introduction[ZLX_ISA_minor_operation_count] =
{
	[ZLX_ISA_minor_operation_mv] = ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_add]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_adda]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_sub]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_geta]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_get8]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_b10]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_baeqz]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_baneqz]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_lda]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_ald]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_sta]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_ast]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_stsa]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_ldsa]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_ld_plus]= ZLX_ISA_zerolox_version_1, //ld+
	[ZLX_ISA_minor_operation_st_plus]= ZLX_ISA_zerolox_version_1,  //st+
	[ZLX_ISA_minor_operation_bieqc]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_bteqa]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_btneqa]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_bieqc_update]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_bineqc_update]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_mvw]= ZLX_ISA_zerolox_version_3,
	[ZLX_ISA_minor_operation_wmv]= ZLX_ISA_zerolox_version_3,
	[ZLX_ISA_minor_operation_wmvw]= ZLX_ISA_zerolox_version_3,
	[ZLX_ISA_minor_operation_blink10]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_bcall10]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_mv01]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_mv01r]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_icx]= ZLX_ISA_zerolox_version_1,
	[ZLX_ISA_minor_operation_icy]= ZLX_ISA_zerolox_version_1,

};

/* R64 has an independent history. Do not infer it from the R32 tables. */
static const ZLX_ISA_zerolox_version_t major_r64_introduction[ZLX_ISA_major_operation_count] = {0};
static const ZLX_ISA_zerolox_version_t minor_r64_introduction[ZLX_ISA_minor_operation_count] = {0};

typedef struct ZLX_ISA_Opcode_change
{
	unsigned generation;
	ZLX_ISA_mode_t mode;
	ZLX_ISA_instruction_type_t type;
	unsigned operation;
}ZLX_ISA_Opcode_change_t;

/* Add only official changes of behaviour here. Generation zero terminates. */
static const ZLX_ISA_Opcode_change_t changes[] =
{
	{0}
};

ZLX_ISA_Version_t ZLX_ISA_get_version(unsigned generation, ZLX_ISA_mode_t mode)
{
	return (ZLX_ISA_Version_t)
	{
		.generation = generation,
		.mode = mode,
		.valid = (mode == ZLX_ISA_mode_r32 && generation >= ZLX_ISA_zerolox_version_1) ||
		         (mode == ZLX_ISA_mode_r64 && generation >= ZLX_ISA_zerolox_version_9),
	};
}

ZLX_ISA_Opcode_version_t ZLX_ISA_get_opcode_version(ZLX_ISA_Version_t version,
	ZLX_ISA_instruction_type_t type, unsigned operation)
{
	ZLX_ISA_Opcode_version_t result = {0};
	if (!version.valid || !ZLX_ISA_get_version(version.generation, version.mode).valid)
		return result;

	unsigned introduced;
	switch (type)
	{
		case ZLX_ISA_instruction_type_major:
			if (operation >= ZLX_ISA_major_operation_count)
				return result;
			introduced = version.mode == ZLX_ISA_mode_r32 ?
				ZLX_ISA_major_instruction_introduction[operation] : major_r64_introduction[operation];
			break;
		case ZLX_ISA_instruction_type_minor:
			if (operation >= ZLX_ISA_minor_operation_count)
				return result;
			introduced = version.mode == ZLX_ISA_mode_r32 ?
				ZLX_ISA_minor_instruction_introduction[operation] : minor_r64_introduction[operation];
			break;
		default:
			return result;
	}
	if (!introduced || introduced > version.generation ||
	    (version.mode == ZLX_ISA_mode_r64 && introduced < ZLX_ISA_zerolox_version_9))
		return result;

	result.introduced = introduced;
	for (unsigned i = 0; changes[i].generation; ++i)
	{
		const ZLX_ISA_Opcode_change_t *change = &changes[i];
		if (change->mode == version.mode && change->type == type && change->operation == operation &&
		    change->generation > introduced && change->generation <= version.generation &&
		    change->generation > result.modified)
			result.modified = change->generation;
	}
	return result;
}
