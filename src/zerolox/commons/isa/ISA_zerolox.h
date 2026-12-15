#ifndef ZLX_ISA_ZEROLOX_HEADER
#define ZLX_ISA_ZEROLOX_HEADER

#include <stdint.h>
#include "stdbool.h"

#define FOR32(X, p) \
	X(p, 1) X(p, 2) X(p, 3) X(p, 4)\
	X(p, 5) X(p, 6) X(p, 7) X(p, 8)\
	X(p, 9) X(p, 10) X(p, 11) X(p, 12)\
	X(p, 13) X(p, 14) X(p, 15) X(p, 16)\
	X(p, 17) X(p, 18) X(p, 19) X(p, 20)\
	X(p, 21) X(p, 22) X(p, 23) X(p, 24)\
	X(p, 25) X(p, 26) X(p, 27) X(p, 28)\
	X(p, 29) X(p, 30) X(p, 31) X(p, 32)

#define FOR32A(X, p, v) \
	X(p, 1, v) X(p, 2, v) X(p, 3, v) X(p, 4, v)\
	X(p, 5, v) X(p, 6, v) X(p, 7, v) X(p, 8, v)\
	X(p, 9, v) X(p, 10, v) X(p, 11, v) X(p, 12, v)\
	X(p, 13, v) X(p, 14, v) X(p, 15, v) X(p, 16, v)\
	X(p, 17, v) X(p, 18, v) X(p, 19, v) X(p, 20, v)\
	X(p, 21, v) X(p, 22, v) X(p, 23, v) X(p, 24, v)\
	X(p, 25, v) X(p, 26, v) X(p, 27, v) X(p, 28, v)\
	X(p, 29, v) X(p, 30, v) X(p, 31, v) X(p, 32, v)


#define ENUM_ENTRY(p, n) p##_##n,
#define ARRAY_ENTRY(p, n, v) [ p ## _ ## n ] = v,




typedef enum ZLX_ISA_register_identifier
{
	ZLX_ISA_register_identifier_zero = 0,
	ZLX_ISA_register_identifier_accumulator = 1,
	ZLX_ISA_register_identifier_stack_pointer = 2,
	ZLX_ISA_register_identifier_return_pointer = 3,
	ZLX_ISA_register_identifier_iterator_x = 4,
	ZLX_ISA_register_identifier_iterator_y = 5,
	ZLX_ISA_register_identifier_counter_x = 6,
	ZLX_ISA_register_identifier_counter_y = 7,
	ZLX_ISA_register_identifier_temporary_0 = 8,
	ZLX_ISA_register_identifier_temporary_1 = 9,
	ZLX_ISA_register_identifier_temporary_2 = 10,
	ZLX_ISA_register_identifier_temporary_3 = 11,
	ZLX_ISA_register_identifier_temporary_4 = 12,
	ZLX_ISA_register_identifier_temporary_5 = 13,
	ZLX_ISA_register_identifier_saved_0 = 14,
	ZLX_ISA_register_identifier_saved_1 = 15,
	ZLX_ISA_register_identifier_saved_2 = 16,
	ZLX_ISA_register_identifier_saved_3 = 17,
	ZLX_ISA_register_identifier_saved_4 = 18,
	ZLX_ISA_register_identifier_saved_5 = 19,
	ZLX_ISA_register_identifier_saved_6 = 20,
	ZLX_ISA_register_identifier_saved_7 = 21,
	ZLX_ISA_register_identifier_saved_8 = 22,
	ZLX_ISA_register_identifier_saved_9 = 23,
	ZLX_ISA_register_identifier_argument_0 = 24,
	ZLX_ISA_register_identifier_argument_1 = 25,
	ZLX_ISA_register_identifier_argument_2 = 26,
	ZLX_ISA_register_identifier_argument_3 = 27,
	ZLX_ISA_register_identifier_argument_4 = 28,
	ZLX_ISA_register_identifier_argument_5 = 29,
	ZLX_ISA_register_identifier_argument_6 = 30,
	ZLX_ISA_register_identifier_argument_7 = 31,
}ZLX_ISA_register_identifier_t;

extern char *ZLX_ISA_Register_string[];

ZLX_ISA_register_identifier_t ZLX_ISA_get_register_number(char *string);

//
//---------------------------------------------------------------------------
//

typedef enum ZLX_ISA_minor_operation
{
	ZLX_ISA_minor_operation_mv,
	ZLX_ISA_minor_operation_add,
	ZLX_ISA_minor_operation_adda,
	ZLX_ISA_minor_operation_sub,
	ZLX_ISA_minor_operation_geta,
	ZLX_ISA_minor_operation_get8,
	ZLX_ISA_minor_operation_b10,
	ZLX_ISA_minor_operation_baeqz,
	ZLX_ISA_minor_operation_baneqz,
	ZLX_ISA_minor_operation_lda,
	ZLX_ISA_minor_operation_ald,
	ZLX_ISA_minor_operation_sta,
	ZLX_ISA_minor_operation_ast,
	ZLX_ISA_minor_operation_stsa,
	ZLX_ISA_minor_operation_ldsa,
	ZLX_ISA_minor_operation_ld_plus, //ld+
	ZLX_ISA_minor_operation_st_plus,  //st+
	ZLX_ISA_minor_operation_bieqc,
	ZLX_ISA_minor_operation_bteqa,
	ZLX_ISA_minor_operation_btneqa,
	ZLX_ISA_minor_operation_bieqc_update,
	ZLX_ISA_minor_operation_bineqc_update,
	/* W transfer slots are allocated for a later ISA generation. */
	ZLX_ISA_minor_operation_mvw = 22,
	ZLX_ISA_minor_operation_wmv,
	ZLX_ISA_minor_operation_wmvw = 24,
	ZLX_ISA_minor_operation_blink10 = 25,
	ZLX_ISA_minor_operation_bcall10 = 26,
	/* Provisional paired register transfers (parallel reads and writes). */
	ZLX_ISA_minor_operation_mv01 = 27,
	ZLX_ISA_minor_operation_mv01r = 28,
	ZLX_ISA_minor_operation_icx = 29,
	ZLX_ISA_minor_operation_icy = 30,
	ZLX_ISA_minor_operation_count, /* Exclusive slot bound, including holes. */
}ZLX_ISA_minor_operation_t;


//minor extraction formats

typedef enum ZLX_ISA_minor_format_type
{
	ZLX_ISA_minor_format_type_invalid,
	ZLX_ISA_minor_format_type_55,
	ZLX_ISA_minor_format_type_532,
	ZLX_ISA_minor_format_type_82,
	ZLX_ISA_minor_format_type_a,
}ZLX_ISA_minor_format_type_t;



typedef struct ZLX_ISA_Minor_format_55
{
	uint8_t a5;
	uint8_t b5;
}ZLX_ISA_Minor_format_55_t;

typedef struct ZLX_ISA_Minor_format_532
{
	/* [op5][width][selector][reg][1] */
	uint8_t reg;
	uint8_t selector;
	uint8_t width;
}ZLX_ISA_Minor_format_532_t;

typedef struct ZLX_ISA_Minor_format_82
{
	/* [op5][selector][payload][1] */
	uint8_t payload;
	uint8_t selector;
}ZLX_ISA_Minor_format_82_t;

typedef struct ZLX_ISA_Minor_format_a
{
	uint16_t aa;
}ZLX_ISA_Minor_format_a_t;


//minor operation class





typedef struct ZLX_ISA_Minor
{
	ZLX_ISA_minor_format_type_t type;
	ZLX_ISA_minor_operation_t operation;
	union
	{
		ZLX_ISA_Minor_format_55_t u__format_55;
		ZLX_ISA_Minor_format_532_t u__format_532;
		ZLX_ISA_Minor_format_82_t u__format_82;
		ZLX_ISA_Minor_format_a_t u__format_a;
	};
}ZLX_ISA_Minor_t;


extern ZLX_ISA_minor_format_type_t ZLX_ISA_Minor_operation_formats[];




//
//
//----------------------------------------------------------------------------------------------
//MAJORS
//
//
//
//inc x0 is all zero's 
//these familes are designed around each operation being the same size in them.
typedef enum ZLX_ISA_major_family
{
	ZLX_ISA_major_family_inc,
	ZLX_ISA_major_family_dec,
	ZLX_ISA_major_family_shl,
	ZLX_ISA_major_family_shr,
	ZLX_ISA_major_family_sha,
	ZLX_ISA_major_family_get5p,
	ZLX_ISA_major_family_get5n,

	ZLX_ISA_major_family_general_size1_1,
	ZLX_ISA_major_family_general_size1_2,
	ZLX_ISA_major_family_general_size2_1,
	ZLX_ISA_major_family_general_size2_2,
	ZLX_ISA_major_family_unique_size_1,
	ZLX_ISA_major_family_unique_size_2,
	ZLX_ISA_major_family_unique_size_3,
}ZLX_ISA_major_family_t;



//not the opcode, just the index of the thing now
typedef enum ZLX_ISA_major_operation
{
	ZLX_ISA_major_operation_invalid, /* zero-initialized decoder holes */
	ZLX_ISA_major_operation_ld,
	ZLX_ISA_major_operation_st,
	ZLX_ISA_major_operation_push8,
	ZLX_ISA_major_operation_push16,
	ZLX_ISA_major_operation_push32,
	ZLX_ISA_major_operation_pop8,
	ZLX_ISA_major_operation_pop16,
	ZLX_ISA_major_operation_pop32,
	ZLX_ISA_major_operation_get16,
	ZLX_ISA_major_operation_get32,
	ZLX_ISA_major_operation_addi,
	ZLX_ISA_major_operation_bneq,
	ZLX_ISA_major_operation_beq,
	ZLX_ISA_major_operation_blt,
	ZLX_ISA_major_operation_bge,
	ZLX_ISA_major_operation_bltu,
	ZLX_ISA_major_operation_bgeu,
	ZLX_ISA_major_operation_jlink,
	ZLX_ISA_major_operation_reserved_ret,
	ZLX_ISA_major_operation_jcall,
	ZLX_ISA_major_operation_jret,
	ZLX_ISA_major_operation_add,
	ZLX_ISA_major_operation_sub,
	ZLX_ISA_major_operation_shll,
	ZLX_ISA_major_operation_shrl,
	ZLX_ISA_major_operation_shra,
	ZLX_ISA_major_operation_xor,
	ZLX_ISA_major_operation_or,
	ZLX_ISA_major_operation_and,
	ZLX_ISA_major_operation_shlli,
	ZLX_ISA_major_operation_shrli,
	ZLX_ISA_major_operation_shrai,
	ZLX_ISA_major_operation_xori,
	ZLX_ISA_major_operation_andi,
	ZLX_ISA_major_operation_ori,
	ZLX_ISA_major_operation_sext,
	ZLX_ISA_major_operation_anda,
	ZLX_ISA_major_operation_xora,
	ZLX_ISA_major_operation_ora,
	ZLX_ISA_major_operation_aand,
	ZLX_ISA_major_operation_axor,
	ZLX_ISA_major_operation_aor,
	ZLX_ISA_major_operation_clt,
	ZLX_ISA_major_operation_cge,
	ZLX_ISA_major_operation_cltu,
	ZLX_ISA_major_operation_cgeu,
	ZLX_ISA_major_operation_ceq,
	ZLX_ISA_major_operation_cneq,
	ZLX_ISA_major_operation_j,
	ZLX_ISA_major_operation_andn,
	ZLX_ISA_major_operation_extb,
	ZLX_ISA_major_operation_bcall21,
	ZLX_ISA_major_operation_blink21,
	ZLX_ISA_major_operation_b21,
	ZLX_ISA_major_operation_addpc,
	ZLX_ISA_major_operation_push3,
	ZLX_ISA_major_operation_pop3,
	/* Start of decoded family IDs. Wire classes are assigned separately. */
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_inc)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_dec)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_shl)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_shr)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_sha)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_get5p)
	FOR32(ENUM_ENTRY,ZLX_ISA_major_operation_get5n)
	ZLX_ISA_major_operation_count /* Exclusive table bound. */
}ZLX_ISA_major_operation_t;

typedef struct ZLX_ISA_major_encoding
{
	uint8_t family;
	uint8_t index;
	bool valid;
}ZLX_ISA_major_encoding_t;

extern const ZLX_ISA_major_operation_t ZLX_ISA_major_decoder[32][32];
extern const ZLX_ISA_major_encoding_t ZLX_ISA_major_encoding[ZLX_ISA_major_operation_count];
extern const uint8_t ZLX_ISA_major_family_size[32];

/* Wire families index the decoder; operation IDs index execution tables. */



typedef enum ZLX_ISA_major_format_type
{
	ZLX_ISA_major_format_type_invalid, /* unassigned opcode table entry */
	ZLX_ISA_major_format_type_5,
	ZLX_ISA_major_format_type_55,
	ZLX_ISA_major_format_type_5_5551,
	ZLX_ISA_major_format_type_5_529,
	ZLX_ISA_major_format_type_23,
	ZLX_ISA_major_format_type_5_5b,
	ZLX_ISA_major_format_type_5_g,
	ZLX_ISA_major_format_type_5_g_g,
	ZLX_ISA_major_format_type_5_556,
	ZLX_ISA_major_format_type_5_52351,
}ZLX_ISA_major_format_type_t;



typedef struct ZLX_ISA_Major_format_5_5551
{
	/* [op10][rs1][0] [rd][move][rs2][direction] */
	uint8_t rs1;
	uint8_t rs2;
	uint8_t move;
	uint8_t rd;
	uint8_t direction;
}ZLX_ISA_Major_format_5_5551_t;

typedef struct ZLX_ISA_Major_format_5_529
{
	/* [op10][base][0] [offset[8:4]][width][offset[3:1]][reg][offset[0]] */
	uint8_t base;
	uint8_t reg;
	uint8_t width;
	uint16_t offset;
}ZLX_ISA_Major_format_5_529_t;

typedef struct ZLX_ISA_Major_format_5
{
	//[opcode][a5][0]
	uint8_t a5;
}ZLX_ISA_Major_format_5_t;

typedef struct ZLX_ISA_Major_format_55
{
	uint8_t a5; /* magnitude */
	uint8_t b5; /* register */
}ZLX_ISA_Major_format_55_t;

typedef struct ZLX_ISA_Major_format_23
{
	//[opcode][a3][b2][0]
	uint8_t a3;
	uint8_t b2;
}ZLX_ISA_Major_format_23_t;

typedef struct ZLX_ISA_Major_format_5_556
{
	/* [op10][r1][0] [widths[5:1]][r3][r2][widths[0]] */
	uint8_t r1;
	uint8_t r2;
	uint8_t r3;
	uint8_t widths;
}ZLX_ISA_Major_format_5_556_t;

typedef struct ZLX_ISA_Major_format_5_52351
{
	//[opcode][a5][0] [b5][c3][d2][e5][f1]
	uint8_t a5;

	uint8_t b5;
	uint8_t c3;
	uint8_t d2;
	uint8_t e5;
	uint8_t f1;

}ZLX_ISA_Major_format_5_52351_t;

typedef struct ZLX_ISA_Major_format_5_5b
{
	/* [op10][rs1][0] [imm[10:6]][imm[5:1]][reg][imm[0]] */
	uint8_t rs1;
	uint8_t reg;
	uint16_t immediate;
}ZLX_ISA_Major_format_5_5b_t;

typedef struct ZLX_ISA_Major_format_5_g
{
	/* [op10][register or displacement high bits][0] [parcel2] */
	uint8_t reg_or_high;
	uint16_t parcel2;
}ZLX_ISA_Major_format_5_g_t;

typedef struct ZLX_ISA_Major_format_5_g_g
{
	/* [op10][rd][0] [parcel2: high half] [parcel3: low half] */
	uint8_t rd;
	uint16_t parcel2;
	uint16_t parcel3;
}ZLX_ISA_Major_format_5_g_g_t;



typedef struct ZLX_ISA_Major
{
	ZLX_ISA_major_operation_t operation;
	ZLX_ISA_major_format_type_t type;
	union
	{
		ZLX_ISA_Major_format_55_t u__format_55;
		ZLX_ISA_Major_format_5_5b_t u__format_5_5b;
		ZLX_ISA_Major_format_5_556_t u__format_5_556;
		ZLX_ISA_Major_format_5_529_t u__format_5_529;
		ZLX_ISA_Major_format_5_52351_t u__format_5_52351;
		ZLX_ISA_Major_format_5_5551_t u__format_5_5551;
		ZLX_ISA_Major_format_23_t u__format_23;
		ZLX_ISA_Major_format_5_t u__foramt_5;
		ZLX_ISA_Major_format_5_g_t u__format_5_g;
		ZLX_ISA_Major_format_5_g_g_t u__format_5_g_g;
	};

}ZLX_ISA_Major_t;


extern ZLX_ISA_major_format_type_t ZLX_ISA_Major_operation_formats[];
extern uint8_t ZLX_ISA_Major_operation_size[];



//

typedef enum ZLX_ISA_zerolox_version
{
	ZLX_ISA_zerolox_version_1,
	ZLX_ISA_zerolox_version_2,
	ZLX_ISA_zerolox_version_3,
}ZLX_ISA_zerolox_version_t;


extern ZLX_ISA_zerolox_version_t ZLX_ISA_major_instruction_introduction[];
extern ZLX_ISA_zerolox_version_t ZLX_ISA_minor_instruction_introduction[];


typedef enum ZLX_ISA_instruction_type
{
	ZLX_ISA_instruction_type_major,
	ZLX_ISA_instruction_type_minor,
}ZLX_ISA_instruction_type_t;


typedef struct ZLX_ISA_Instruction
{
	ZLX_ISA_instruction_type_t type;
	uint8_t size;
	union
	{
		ZLX_ISA_Major_t u__major;
		ZLX_ISA_Minor_t u__minor;
	};
}ZLX_ISA_Instruction_t;





typedef struct ZLX_ISA_Parcel
{
	uint16_t parcel;
}ZLX_ISA_Parcel_t;


/* Fetch width in parcels, or zero if the class hierarchy has no width.
 * A known width alone does not establish that an encoding is executable. */
uint8_t ZLX_ISA_parcel_count(uint16_t first);

//continue to push into the parcel, it fills then return true on completion
bool ZLX_ISA_decode_instruction(ZLX_ISA_Instruction_t *instruction, ZLX_ISA_Parcel_t parcels[8], int *count, int position);



extern char *ZLX_ISA_opcodes[];







#endif



