#ifndef __ZLX_EMU_MACHINE_HEADER__
#define __ZLX_EMU_MACHINE_HEADER__

#include "EMU__CPU.h"
#include "EMU_Memory.h"

#define ZLX_MACHINE_DEFAULT_MEMORY_ALLOC 1024 * 1024


//this machine is hard coded for simplicity,
typedef struct ZLX_EMU_Machine
{


	ZLX_EMU__CPU_t *p__cpu;
	ZLX_EMU_Memory_t *p__memory;
	ZLX_EMU_R32Mapping_t *r32_mappings;
	size_t r32_mapping_count;

}ZLX_EMU_Machine_t;

ZLX_EMU_Machine_t *ZLX_EMU_init_Machine();

//loads a binary image into the machine
void ZLX_EMU_load_image_Machine(ZLX_EMU_Machine_t *machine, char *_image, uint64_t _size);

void ZLX_EMU_step_Machine(ZLX_EMU_Machine_t *machine);

/* The loader sets up R registers and the local SP before entering the view. */
bool ZLX_EMU_enter_r32_Machine(ZLX_EMU_Machine_t *machine, uint32_t entry,
                             uint64_t continuation, const ZLX_EMU_R32Mapping_t *mappings,
                             size_t mapping_count);
bool ZLX_EMU_is_r32_Machine(const ZLX_EMU_Machine_t *machine);

void ZLX_EMU_free_Machine(ZLX_EMU_Machine_t *machine);

#endif
