#include "MY_commons.h"
#include "isa/ISA_zerolox.h"
#include "SYTX_syntax.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>


ZLX_SYTX_Mnemonic_t ZLX_SYTX_mnemonics[] = 
{
	{.type = ZLX_ISA_instruction_type_minor, .form = ZLX_SYTX_pattern_form_2_register, .a__mnemonic = "mv", .opcode = ZLX_ISA_minor_operation_mv},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "add", .opcode = ZLX_ISA_minor_operation_add },
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "adda",.opcode = ZLX_ISA_minor_operation_adda},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "sub", .opcode = ZLX_ISA_minor_operation_sub},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "geta", .opcode = ZLX_ISA_minor_operation_geta}, 
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "get8", .opcode = ZLX_ISA_minor_operation_get8},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "b", .opcode = ZLX_ISA_minor_operation_b10},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "baeqz", .opcode = ZLX_ISA_minor_operation_baeqz },
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "baneqz", .opcode = ZLX_ISA_minor_operation_baneqz},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "lda", .opcode = ZLX_ISA_minor_operation_lda},  
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "ald", .opcode = ZLX_ISA_minor_operation_ald},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "sta", .opcode = ZLX_ISA_minor_operation_sta},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "ast", .opcode =ZLX_ISA_minor_operation_ast},	
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "stsa", .opcode = ZLX_ISA_minor_operation_stsa},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "ldsa",.opcode = ZLX_ISA_minor_operation_ldsa},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "ld+a", .opcode = ZLX_ISA_minor_operation_ld_plus}, 
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "st+a", .opcode = ZLX_ISA_minor_operation_st_plus},  
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "bieqc", .opcode = ZLX_ISA_minor_operation_bieqc},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "bteqa", .opcode = ZLX_ISA_minor_operation_bteqa},
	{.type = ZLX_ISA_instruction_type_minor, .a__mnemonic = "btneqa", .opcode = ZLX_ISA_minor_operation_btneqa},
	{.type = ZLX_ISA_instruction_type_minor, .form = ZLX_SYTX_pattern_form_iterator_branch, .a__mnemonic = "bieqc+", .opcode = ZLX_ISA_minor_operation_bieqc_update},
	{.type = ZLX_ISA_instruction_type_minor, .form = ZLX_SYTX_pattern_form_iterator_branch, .a__mnemonic = "bineqc+", .opcode = ZLX_ISA_minor_operation_bineqc_update},
	{.type = ZLX_ISA_instruction_type_minor, .form = ZLX_SYTX_pattern_form_displacement, .a__mnemonic = "bcall10", .opcode = ZLX_ISA_minor_operation_bcall10},
	{.type = ZLX_ISA_instruction_type_minor, .form = ZLX_SYTX_pattern_form_displacement, .a__mnemonic = "blink10", .opcode = ZLX_ISA_minor_operation_blink10},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_displacement, .a__mnemonic = "bcall21", .opcode = ZLX_ISA_major_operation_bcall21},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_displacement, .a__mnemonic = "blink21", .opcode = ZLX_ISA_major_operation_blink21},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_displacement, .a__mnemonic = "b21", .opcode = ZLX_ISA_major_operation_b21},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_signed_immediate_pair,
	 .a__mnemonic = "addi", .opcode = ZLX_ISA_major_operation_inc_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_signed_immediate_pair,
	 .a__mnemonic = "get5", .opcode = ZLX_ISA_major_operation_get5p_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "inc", .opcode = ZLX_ISA_major_operation_inc_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "dec", .opcode = ZLX_ISA_major_operation_dec_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "getpos", .opcode = ZLX_ISA_major_operation_get5p_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "getneg", .opcode = ZLX_ISA_major_operation_get5n_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "slli", .opcode = ZLX_ISA_major_operation_shl_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "srli", .opcode = ZLX_ISA_major_operation_shr_1},
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_register_immediate,
	 .a__mnemonic = "srai", .opcode = ZLX_ISA_major_operation_sha_1},
#define MAJOR_MNEMONIC_ALIAS(name, operation, form_name) \
	{.type = ZLX_ISA_instruction_type_major, .form = ZLX_SYTX_pattern_form_##form_name, \
	 .a__mnemonic = #name, .opcode = ZLX_ISA_major_operation_##operation}
#define MAJOR_MNEMONIC(name, form_name) MAJOR_MNEMONIC_ALIAS(name, name, form_name)
	MAJOR_MNEMONIC(j, register),
	MAJOR_MNEMONIC(addpc, register),
	MAJOR_MNEMONIC(jlink, register),
	MAJOR_MNEMONIC(jcall, register),
	MAJOR_MNEMONIC(jret, register),
	MAJOR_MNEMONIC(push3, sized_register_triplet),
	MAJOR_MNEMONIC(pop3, sized_register_triplet),
	MAJOR_MNEMONIC(add, register_ultra),
	MAJOR_MNEMONIC(sub, register_ultra),
	MAJOR_MNEMONIC_ALIAS(sll, shll, register_ultra),
	MAJOR_MNEMONIC_ALIAS(srl, shrl, register_ultra),
	MAJOR_MNEMONIC_ALIAS(sra, shra, register_ultra),
	MAJOR_MNEMONIC(xor, register_ultra),
	MAJOR_MNEMONIC(or, register_ultra),
	MAJOR_MNEMONIC(and, register_ultra),
	MAJOR_MNEMONIC(andn, register_ultra),
	MAJOR_MNEMONIC(clt, register_ultra),
	MAJOR_MNEMONIC(cge, register_ultra),
	MAJOR_MNEMONIC(cltu, register_ultra),
	MAJOR_MNEMONIC(cgeu, register_ultra),
	MAJOR_MNEMONIC(ceq, register_ultra),
	MAJOR_MNEMONIC(cneq, register_ultra),
	MAJOR_MNEMONIC(addi, register_register_immediate),
	MAJOR_MNEMONIC_ALIAS(slli, shlli, register_register_immediate),
	MAJOR_MNEMONIC_ALIAS(srli, shrli, register_register_immediate),
	MAJOR_MNEMONIC_ALIAS(srai, shrai, register_register_immediate),
	MAJOR_MNEMONIC(xori, register_register_immediate),
	MAJOR_MNEMONIC(andi, register_register_immediate),
	MAJOR_MNEMONIC(ori, register_register_immediate),
	MAJOR_MNEMONIC(extb, register_register_immediate),
	MAJOR_MNEMONIC(sext, register_register_immediate),
	MAJOR_MNEMONIC(anda, register),
	MAJOR_MNEMONIC(xora, register),
	MAJOR_MNEMONIC(ora, register),
	MAJOR_MNEMONIC(aand, register),
	MAJOR_MNEMONIC(axor, register),
	MAJOR_MNEMONIC(aor, register),
#undef MAJOR_MNEMONIC
#undef MAJOR_MNEMONIC_ALIAS

};




char *ZLX_SYTX_instruction_postfix_keywords[] = 
{
	[ZLX_SYTX_instruction_postfix_invalid] = NULL, 
	[ZLX_SYTX_instruction_postfix_none] = NULL,
	[ZLX_SYTX_instruction_postfix_8] = "8",
	[ZLX_SYTX_instruction_postfix_16] = "16",
	[ZLX_SYTX_instruction_postfix_32] = "32"

};

const size_t ZLX_SYTX_instruction_postfix_count = MY_ARRAY_SIZE(ZLX_SYTX_instruction_postfix_keywords);
const size_t ZLX_SYTX_mnemonics_count = MY_ARRAY_SIZE(ZLX_SYTX_mnemonics);




int ZLX_SYTX_find_mnemonic(char *string, ZLX_SYTX_instruction_prefix_t prefix)
{
	for (size_t i = 0; i < ZLX_SYTX_mnemonics_count; ++i)
	{
		const ZLX_SYTX_Mnemonic_t *entry = &ZLX_SYTX_mnemonics[i];
		if (prefix == ZLX_SYTX_instruction_prefix_minor && entry->type != ZLX_ISA_instruction_type_minor)
			continue;
		if (prefix == ZLX_SYTX_instruction_prefix_natural && entry->type != ZLX_ISA_instruction_type_major)
			continue;
		if (strcmp(entry->a__mnemonic, string) == 0)
			return (int)i;
	}
	return -1;
}

int ZLX_SYTX_get_mnemonic_code(char *string)
{
	return ZLX_SYTX_find_mnemonic(string, ZLX_SYTX_instruction_prefix_none);
}

ZLX_SYTX_instruction_postfix_t ZLX_SYTX_get_instruction_postfix(char *string)
{
	if(string == NULL)
		return ZLX_SYTX_instruction_postfix_invalid;
	int id = ZLX_SYTX_instruction_postfix_invalid;
	for(int i = 2; i < ZLX_SYTX_instruction_postfix_count; ++i)
	{
		
		if(strcmp(ZLX_SYTX_instruction_postfix_keywords[i], string) == 0)
		{
			id = i;
			break;
		}
	}
	return id;

}
ZLX_SYTX_instruction_prefix_t ZLX_SYTX_get_instruction_prefix(char *string)
{
	if(strcmp("m", string) == 0)
		return ZLX_SYTX_instruction_prefix_minor;
	else if(strcmp("n", string) == 0)
		return ZLX_SYTX_instruction_prefix_natural;
	else if(string[0] == '\0')
		return ZLX_SYTX_instruction_prefix_invalid;
	else
		return ZLX_SYTX_instruction_prefix_none;
}


