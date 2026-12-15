#ifndef ZLX_ISA_VERSIONS_HEADER
#define ZLX_ISA_VERSIONS_HEADER

#include "ISA_zerolox.h"

typedef enum ZLX_ISA_zerolox_version
{
	ZLX_ISA_zerolox_version_undefined = 0,
	ZLX_ISA_zerolox_version_1 = 1,
	ZLX_ISA_zerolox_version_2,
	ZLX_ISA_zerolox_version_3,
	ZLX_ISA_zerolox_version_4,
	ZLX_ISA_zerolox_version_5,
	ZLX_ISA_zerolox_version_6,
	ZLX_ISA_zerolox_version_7,
	ZLX_ISA_zerolox_version_8,
	ZLX_ISA_zerolox_version_9,
}ZLX_ISA_zerolox_version_t;

typedef enum ZLX_ISA_mode
{
	ZLX_ISA_mode_r32,
	ZLX_ISA_mode_r64,
}ZLX_ISA_mode_t;

typedef struct ZLX_ISA_Version
{
	unsigned generation;
	ZLX_ISA_mode_t mode;
	bool valid;
}ZLX_ISA_Version_t;

typedef struct ZLX_ISA_Opcode_version
{
	unsigned introduced; /* Zero when not defined for the selected generation. */
	unsigned modified;   /* Latest official behaviour change, or zero. */
}ZLX_ISA_Opcode_version_t;

extern const ZLX_ISA_zerolox_version_t ZLX_ISA_major_instruction_introduction[ZLX_ISA_major_operation_count];
extern const ZLX_ISA_zerolox_version_t ZLX_ISA_minor_instruction_introduction[ZLX_ISA_minor_operation_count];

/* Processor generation is numerical, e.g. ZLX-9 = 9. */
ZLX_ISA_Version_t ZLX_ISA_get_version(unsigned generation, ZLX_ISA_mode_t mode);
ZLX_ISA_Opcode_version_t ZLX_ISA_get_opcode_version(ZLX_ISA_Version_t version,
	ZLX_ISA_instruction_type_t type, unsigned operation);

#endif
