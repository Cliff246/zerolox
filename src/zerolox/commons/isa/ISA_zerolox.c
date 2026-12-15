#include "ISA_zerolox.h"
#include "MY_commons.h"
#include <string.h>
#include <stdlib.h>
#include <stdio.h>



char *ZLX_ISA_Register_string[] = 
{
	[ZLX_ISA_register_identifier_zero]= "z0",
	[ZLX_ISA_register_identifier_accumulator] = "ac",
	[ZLX_ISA_register_identifier_stack_pointer] = "sp",
	[ZLX_ISA_register_identifier_return_pointer] = "rp",
	[ZLX_ISA_register_identifier_iterator_x] = "ix",
	[ZLX_ISA_register_identifier_iterator_y] = "iy",
	[ZLX_ISA_register_identifier_counter_x] = "cx",
	[ZLX_ISA_register_identifier_counter_y] = "cy",
	[ZLX_ISA_register_identifier_temporary_0] = "t0",
	[ZLX_ISA_register_identifier_temporary_1] = "t1",
	[ZLX_ISA_register_identifier_temporary_2] = "t2",
	[ZLX_ISA_register_identifier_temporary_3] = "t3",
	[ZLX_ISA_register_identifier_temporary_4] = "t4",
	[ZLX_ISA_register_identifier_temporary_5] = "t5",
	[ZLX_ISA_register_identifier_saved_0] = "s0",
	[ZLX_ISA_register_identifier_saved_1] = "s1",
	[ZLX_ISA_register_identifier_saved_2] = "s2",
	[ZLX_ISA_register_identifier_saved_3] = "s3",
	[ZLX_ISA_register_identifier_saved_4] = "s4",
	[ZLX_ISA_register_identifier_saved_5] = "s5",
	[ZLX_ISA_register_identifier_saved_6] = "s6",
	[ZLX_ISA_register_identifier_saved_7] = "s7",
	[ZLX_ISA_register_identifier_saved_8] = "s8",
	[ZLX_ISA_register_identifier_saved_9] = "s9",
	[ZLX_ISA_register_identifier_argument_0] = "a0",
	[ZLX_ISA_register_identifier_argument_1] = "a1",
	[ZLX_ISA_register_identifier_argument_2] = "a2",
	[ZLX_ISA_register_identifier_argument_3] = "a3",
	[ZLX_ISA_register_identifier_argument_4] = "a4",
	[ZLX_ISA_register_identifier_argument_5] = "a5",
	[ZLX_ISA_register_identifier_argument_6] = "a6",
	[ZLX_ISA_register_identifier_argument_7] = "a7",

};

ZLX_ISA_register_identifier_t ZLX_ISA_get_register_number(char *string)
{
	int found = -1;
	for(int i = 0; i < 32; ++i)
	{
		if(strcmp(string, ZLX_ISA_Register_string[i]) == 0)
		{
			found = i;
			break;
		}
	}
	if(found == -1)
		MY_FAULT("string is not a register");
	return (ZLX_ISA_register_identifier_t) found;
}

ZLX_ISA_minor_format_type_t ZLX_ISA_Minor_operation_formats[ZLX_ISA_minor_operation_count] =
{
	[ZLX_ISA_minor_operation_bcall10] = ZLX_ISA_minor_format_type_a,
	[ZLX_ISA_minor_operation_blink10] = ZLX_ISA_minor_format_type_a,
	[ZLX_ISA_minor_operation_mv] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_mv01] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_mv01r] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_icx] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_icy] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_add] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_adda] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_sub] = ZLX_ISA_minor_format_type_55,
	[ZLX_ISA_minor_operation_geta] = ZLX_ISA_minor_format_type_a,
	[ZLX_ISA_minor_operation_bieqc_update] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_bineqc_update] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_get8] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_b10] = ZLX_ISA_minor_format_type_a, 
	[ZLX_ISA_minor_operation_baeqz] = ZLX_ISA_minor_format_type_a,
	[ZLX_ISA_minor_operation_baneqz] = ZLX_ISA_minor_format_type_a,
	[ZLX_ISA_minor_operation_lda] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_ald] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_sta] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_ast] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_ldsa] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_stsa] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_bieqc] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_ld_plus] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_st_plus] = ZLX_ISA_minor_format_type_532,
	[ZLX_ISA_minor_operation_bteqa] = ZLX_ISA_minor_format_type_82,
	[ZLX_ISA_minor_operation_btneqa] = ZLX_ISA_minor_format_type_82,

};


ZLX_ISA_major_format_type_t ZLX_ISA_Major_operation_formats[ZLX_ISA_major_operation_count] =
{

	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_inc, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_dec, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shl, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shr, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_sha, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5p, ZLX_ISA_major_format_type_55)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5n, ZLX_ISA_major_format_type_55)
	[ZLX_ISA_major_operation_ld] = ZLX_ISA_major_format_type_5_529 ,
	[ZLX_ISA_major_operation_st] = ZLX_ISA_major_format_type_5_529 ,
	[ZLX_ISA_major_operation_push8] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_push16] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_push32] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_push3] = ZLX_ISA_major_format_type_5_556,
	[ZLX_ISA_major_operation_pop3] = ZLX_ISA_major_format_type_5_556,
	[ZLX_ISA_major_operation_pop8] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_pop16] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_pop32] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_bcall21] = ZLX_ISA_major_format_type_5_g,
	[ZLX_ISA_major_operation_blink21] = ZLX_ISA_major_format_type_5_g,
	[ZLX_ISA_major_operation_b21] = ZLX_ISA_major_format_type_5_g,
	[ZLX_ISA_major_operation_addpc] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_get16] = ZLX_ISA_major_format_type_5_g,
	[ZLX_ISA_major_operation_get32] = ZLX_ISA_major_format_type_5_g_g,


	[ZLX_ISA_major_operation_addi] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_bneq] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_beq] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_blt] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_bge] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_bltu] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_bgeu] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_j] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_jlink] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_jcall] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_jret] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_add] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_sub] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_shll] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_shrl] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_shra] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_xor] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_or] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_and] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_andn] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_clt] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_cge] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_cltu] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_cgeu] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_ceq] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_cneq] = ZLX_ISA_major_format_type_5_5551,
	[ZLX_ISA_major_operation_shlli] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_shrli] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_shrai] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_xori] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_andi] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_ori] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_extb] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_sext] = ZLX_ISA_major_format_type_5_5b,
	[ZLX_ISA_major_operation_anda] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_xora] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_ora] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_aand] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_axor] = ZLX_ISA_major_format_type_5,
	[ZLX_ISA_major_operation_aor] = ZLX_ISA_major_format_type_5,
};

uint8_t ZLX_ISA_Major_operation_size[] = 
{
	[ZLX_ISA_major_format_type_5] = 1,
	[ZLX_ISA_major_format_type_55] = 1,
	[ZLX_ISA_major_format_type_5_5551] = 2,
	[ZLX_ISA_major_format_type_5_529] = 2,
	[ZLX_ISA_major_format_type_23] = 1,
	[ZLX_ISA_major_format_type_5_5b] = 2,
	[ZLX_ISA_major_format_type_5_g] = 2,
	[ZLX_ISA_major_format_type_5_g_g] = 3,
	[ZLX_ISA_major_format_type_5_556] = 2,
	[ZLX_ISA_major_format_type_5_52351] = 2
};

ZLX_ISA_zerolox_version_t ZLX_ISA_major_instruction_introduction[ZLX_ISA_major_operation_count] =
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

ZLX_ISA_zerolox_version_t ZLX_ISA_minor_instruction_introduction[ZLX_ISA_minor_operation_count] =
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



/* A 5-bit family selects both the fetch width and a 32-entry page of
 * decoded operation IDs. Zero-initialized slots are invalid. */
const uint8_t ZLX_ISA_major_family_size[32] =
{
	[ZLX_ISA_major_family_inc] = 1,
	[ZLX_ISA_major_family_dec] = 1,
	[ZLX_ISA_major_family_shl] = 1,
	[ZLX_ISA_major_family_shr] = 1,
	[ZLX_ISA_major_family_sha] = 1,
	[ZLX_ISA_major_family_get5p] = 1,
	[ZLX_ISA_major_family_get5n] = 1,
	[ZLX_ISA_major_family_general_size1_1] = 1,
	[ZLX_ISA_major_family_general_size1_2] = 1,
	[ZLX_ISA_major_family_general_size2_1] = 2,
	[ZLX_ISA_major_family_general_size2_2] = 2,
	[ZLX_ISA_major_family_unique_size_1] = 1,
	[ZLX_ISA_major_family_unique_size_2] = 2,
	[ZLX_ISA_major_family_unique_size_3] = 3,
};

/* One allocation defines both directions; enum ordering is not a wire format. */
#define ZLX_ISA_MAJOR_ORDINARY(X) \
	X(general_size1_1, 0, push8) \
	X(general_size1_1, 1, push16) \
	X(general_size1_1, 2, push32) \
	X(general_size1_1, 3, pop8) \
	X(general_size1_1, 4, pop16) \
	X(general_size1_1, 5, pop32) \
	X(general_size1_1, 6, jlink) \
	X(general_size1_1, 7, jcall) \
	X(general_size1_1, 8, jret) \
	X(general_size1_1, 9, anda) \
	X(general_size1_1, 10, xora) \
	X(general_size1_1, 11, ora) \
	X(general_size1_1, 12, aand) \
	X(general_size1_1, 13, axor) \
	X(general_size1_1, 14, aor) \
	X(general_size1_1, 15, j) \
	X(general_size1_1, 16, addpc) \
	X(general_size2_1, 0, ld) \
	X(general_size2_1, 1, st) \
	X(general_size2_1, 2, get16) \
	X(general_size2_1, 3, addi) \
	X(general_size2_1, 4, bneq) \
	X(general_size2_1, 5, beq) \
	X(general_size2_1, 6, blt) \
	X(general_size2_1, 7, bge) \
	X(general_size2_1, 8, bltu) \
	X(general_size2_1, 9, bgeu) \
	X(general_size2_1, 10, add) \
	X(general_size2_1, 11, sub) \
	X(general_size2_1, 12, shll) \
	X(general_size2_1, 13, shrl) \
	X(general_size2_1, 14, shra) \
	X(general_size2_1, 15, xor) \
	X(general_size2_1, 16, or) \
	X(general_size2_1, 17, and) \
	X(general_size2_1, 18, shlli) \
	X(general_size2_1, 19, shrli) \
	X(general_size2_1, 20, shrai) \
	X(general_size2_1, 21, xori) \
	X(general_size2_1, 22, andi) \
	X(general_size2_1, 23, ori) \
	X(general_size2_1, 24, sext) \
	X(general_size2_1, 25, clt) \
	X(general_size2_1, 26, cge) \
	X(general_size2_1, 27, cltu) \
	X(general_size2_1, 28, cgeu) \
	X(general_size2_1, 29, ceq) \
	X(general_size2_1, 30, cneq) \
	X(general_size2_1, 31, andn) \
	X(general_size2_2, 0, extb) \
	X(general_size2_2, 1, bcall21) \
	X(general_size2_2, 2, blink21) \
	X(general_size2_2, 3, b21) \
	X(general_size2_2, 4, push3) \
	X(general_size2_2, 5, pop3) \
	X(unique_size_3, 0, get32)

#define ZLX_ISA_MAJOR_COMPACT(X) \
	X(inc) \
	X(dec) \
	X(shl) \
	X(shr) \
	X(sha) \
	X(get5p) \
	X(get5n)

#define DECODE_COMPACT(family) [ZLX_ISA_major_family_##family] = {FOR32(ENUM_ENTRY, ZLX_ISA_major_operation_##family)},
#define DECODE_ORDINARY(family, index, op) [ZLX_ISA_major_family_##family][index] = ZLX_ISA_major_operation_##op,

const ZLX_ISA_major_operation_t ZLX_ISA_major_decoder[32][32] =
{
	ZLX_ISA_MAJOR_COMPACT(DECODE_COMPACT)
	ZLX_ISA_MAJOR_ORDINARY(DECODE_ORDINARY)
};

#undef DECODE_COMPACT
#undef DECODE_ORDINARY

#define ENCODE_COMPACT_ENTRY(p, n, family) [p##_##n] = {ZLX_ISA_major_family_##family, (n) - 1, true},
#define ENCODE_COMPACT(family) FOR32A(ENCODE_COMPACT_ENTRY, ZLX_ISA_major_operation_##family, family)
#define ENCODE_ORDINARY(family, index, op) [ZLX_ISA_major_operation_##op] = {ZLX_ISA_major_family_##family, index, true},

const ZLX_ISA_major_encoding_t ZLX_ISA_major_encoding[ZLX_ISA_major_operation_count] =
{
	ZLX_ISA_MAJOR_COMPACT(ENCODE_COMPACT)
	ZLX_ISA_MAJOR_ORDINARY(ENCODE_ORDINARY)
};

#undef ENCODE_COMPACT_ENTRY
#undef ENCODE_COMPACT
#undef ENCODE_ORDINARY
#undef ZLX_ISA_MAJOR_COMPACT
#undef ZLX_ISA_MAJOR_ORDINARY

char *ZLX_ISA_opcodes[] =
{
	[0] = ""
};




uint8_t ZLX_ISA_parcel_count(uint16_t first)
{
	if (first & 1)
		return 1;
	return ZLX_ISA_major_family_size[first >> 11];
}

bool ZLX_ISA_decode_instruction(ZLX_ISA_Instruction_t *instruction, ZLX_ISA_Parcel_t parcels[8], int *count, int position)
{
	if(instruction == NULL || parcels == NULL || count == NULL || position < 0 || position >= 8)
	{
		return false;
	}

	uint16_t first = parcels[0].parcel;

	if(position == 0)
	{
		if(first & 1)
		{
			// Minor: [opcode5][operands10][1]
			uint32_t opcode = (first >> 11) & 0x1F;
			if(opcode >= sizeof(ZLX_ISA_Minor_operation_formats) / sizeof(ZLX_ISA_Minor_operation_formats[0]))
			{
				*count = 0;
				return false;
			}

			instruction->type = ZLX_ISA_instruction_type_minor;
			instruction->u__minor.operation = (ZLX_ISA_minor_operation_t)opcode;
			ZLX_ISA_minor_format_type_t type = ZLX_ISA_Minor_operation_formats[opcode];
			instruction->u__minor.type = type;
			*count = 1;

			switch(type)
			{
				case ZLX_ISA_minor_format_type_a:
					instruction->u__minor.u__format_a.aa = (first >> 1) & 0x3FF;
					break;
				case ZLX_ISA_minor_format_type_55:
					instruction->u__minor.u__format_55.a5 = (first >> 6) & 0x1F;
					instruction->u__minor.u__format_55.b5 = (first >> 1) & 0x1F;
					break;
				case ZLX_ISA_minor_format_type_82:
					instruction->u__minor.u__format_82.selector = (first >> 9) & 0x3;
					instruction->u__minor.u__format_82.payload = (first >> 1) & 0xFF;
					break;
				case ZLX_ISA_minor_format_type_532:
					instruction->u__minor.u__format_532.width = (first >> 9) & 0x3;
					instruction->u__minor.u__format_532.selector = (first >> 6) & 0x7;
					instruction->u__minor.u__format_532.reg = (first >> 1) & 0x1F;
					break;
				default:
					*count = 0;
					return false;
			}
			instruction->size = *count;
			return true;
		}

		unsigned field = (first >> 6) & 31;
		ZLX_ISA_major_operation_t op = ZLX_ISA_major_decoder[first >> 11][field];
		*count = ZLX_ISA_parcel_count(first);
		if (*count == 0 || op == ZLX_ISA_major_operation_invalid ||
		    (unsigned)op >= ZLX_ISA_major_operation_count ||
		    ZLX_ISA_Major_operation_size[ZLX_ISA_Major_operation_formats[op]] != *count)
		{
			*count = 0;
			return false;
		}
		instruction->type = ZLX_ISA_instruction_type_major;
		instruction->u__major.operation = op;
		instruction->u__major.type = ZLX_ISA_Major_operation_formats[op];
		if(*count > 1)
		{
			return false;
		}
	}
	else
	{
		// The caller appends parcels in order. Decode when the final one arrives.
		if(instruction->type != ZLX_ISA_instruction_type_major || position + 1 != *count)
		{
			return false;
		}
	}

	uint16_t second = *count > 1 ? parcels[1].parcel : 0;
	uint16_t third = *count > 2 ? parcels[2].parcel : 0;
	uint8_t a5 = (first >> 1) & 0x1F;

	switch(instruction->u__major.type)
	{
		case ZLX_ISA_major_format_type_55:
			instruction->u__major.u__format_55.a5 = ((first >> 6) & 31) + 1;
			instruction->u__major.u__format_55.b5 = a5;
			break;
		case ZLX_ISA_major_format_type_5:
			instruction->u__major.u__foramt_5.a5 = a5;
			break;
		case ZLX_ISA_major_format_type_23:
			instruction->u__major.u__format_23.a3 = (first >> 3) & 0x7;
			instruction->u__major.u__format_23.b2 = (first >> 1) & 0x3;
			break;
		case ZLX_ISA_major_format_type_5_5551:
			instruction->u__major.u__format_5_5551.rs1 = a5;
			instruction->u__major.u__format_5_5551.rs2 = (second >> 1) & 0x1F;
			instruction->u__major.u__format_5_5551.move = (second >> 6) & 0x1F;
			instruction->u__major.u__format_5_5551.rd = (second >> 11) & 0x1F;
			instruction->u__major.u__format_5_5551.direction = second & 1;
			break;
		case ZLX_ISA_major_format_type_5_529:
			instruction->u__major.u__format_5_529.base = a5;
			instruction->u__major.u__format_5_529.offset =
				((second >> 11) << 4) | (((second >> 6) & 0x7) << 1) | (second & 1);
			instruction->u__major.u__format_5_529.reg = (second >> 1) & 0x1F;
			instruction->u__major.u__format_5_529.width = (second >> 9) & 0x3;
			break;
		case ZLX_ISA_major_format_type_5_5b:
			instruction->u__major.u__format_5_5b.rs1 = a5;
			instruction->u__major.u__format_5_5b.immediate =
				((second >> 6) << 1) | (second & 1);
			instruction->u__major.u__format_5_5b.reg = (second >> 1) & 0x1F;
			break;
		case ZLX_ISA_major_format_type_5_g:
			instruction->u__major.u__format_5_g.reg_or_high = a5;
			instruction->u__major.u__format_5_g.parcel2 = second;
			break;
		case ZLX_ISA_major_format_type_5_g_g:
			instruction->u__major.u__format_5_g_g.rd = a5;
			instruction->u__major.u__format_5_g_g.parcel2 = second;
			instruction->u__major.u__format_5_g_g.parcel3 = third;
			break;
		case ZLX_ISA_major_format_type_5_556:
			instruction->u__major.u__format_5_556.r1 = a5;
			instruction->u__major.u__format_5_556.widths = ((second >> 11) << 1) | (second & 1);
			instruction->u__major.u__format_5_556.r2 = (second >> 1) & 0x1F;
			instruction->u__major.u__format_5_556.r3 = (second >> 6) & 0x1F;
			break;
		case ZLX_ISA_major_format_type_5_52351:
			instruction->u__major.u__format_5_52351.a5 = a5;
			instruction->u__major.u__format_5_52351.b5 = (second >> 11) & 0x1F;
			instruction->u__major.u__format_5_52351.c3 = (second >> 8) & 0x7;
			instruction->u__major.u__format_5_52351.d2 = (second >> 6) & 0x3;
			instruction->u__major.u__format_5_52351.e5 = (second >> 1) & 0x1F;
			instruction->u__major.u__format_5_52351.f1 = second & 1;
			break;
		default:
			*count = 0;
			return false;
	}
	instruction->size = *count;
	return true;
}


