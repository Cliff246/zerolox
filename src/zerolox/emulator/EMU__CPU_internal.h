#ifndef ZLX_EMU__CPU_INTERNAL_HEADER
#define ZLX_EMU__CPU_INTERNAL_HEADER

#include "EMU__CPU.h"
#include "EMU_Machine.h"
#include "EMU_Memory.h"
#include <MY_commons.h>

#define OPERATION(name) static ZLX_EMU__CPU_output_t name(ZLX_EMU_Machine_t *machine, ZLX_EMU__CPU_parameters_t paramaters)



#define OPERATION_SETUP \
	ZLX_EMU__CPU_t *cpu = machine->p__cpu;\
	ZLX_EMU__CPU_output_t output = {0};\
	ZLX_EMU_Memory_t *memory = machine->p__memory;\




#define ZLX_PC_MAX (UINT32_MAX - 1)

static inline uint32_t add_pc_saturated(uint32_t pc, int32_t displacement)
{
	if (displacement < 0)
	{
		uint32_t magnitude = (uint32_t)(-(int64_t)displacement);
		return magnitude > pc ? 0 : pc - magnitude;
	}

	return (uint32_t)displacement > ZLX_PC_MAX - pc
		? ZLX_PC_MAX : pc + (uint32_t)displacement;
}

enum {return_pointer_slot_bytes = 4};

static inline uint32_t imm2_size_to_bytes(uint8_t imm2)
{
	imm2 &= 0x3;

	uint32_t size = 0;
	switch(imm2)
	{
		// size = 8
		case 0:
			size = 1;
			break;
		// size = 16
		case 1:
			size = 2;
			break;
		// size = 32
		case 2:
			size = 4;
			break;
		default:
			MY_TODO;
			break;
	}
	return size;

}


//this will be capped to the max size of the type
static inline uint64_t load_variable_size_data(ZLX_EMU_Memory_t *memory, uint32_t address, uint8_t size)
{
	uint64_t data = 0;
	if(size == 0 || size > 4)
		MY_FAULT("size must be x >= 1 && x <= 4");
	switch(size)
	{
		case 1:
			data = ZLX_EMU_read_8_Memory(memory, address);
			break;
		case 2:
			data = ZLX_EMU_read_16_Memory(memory, address);
			break;
		case 4:
			data = ZLX_EMU_read_32_Memory(memory, address);
			break;

		default:
			MY_FAULT("invalid set of  size");
			break;
	}
	uint64_t cap = MY_cap_to_bytes(data, size);
	return cap;
}

//this will be capped to the max size of the type
static inline void store_variable_size_data(ZLX_EMU_Memory_t *memory, uint32_t address, uint64_t data, uint8_t size)
{
	if(size == 0 || size > 4)
		MY_FAULT("size must be x >= 1 && x <= 4");
	switch(size)
	{
		case 1:
			ZLX_EMU_write_8_Memory(memory, address, data);
			break;
		case 2:
			ZLX_EMU_write_16_Memory(memory, address, data);
			break;
		case 4:
			ZLX_EMU_write_32_Memory(memory, address, data);
			break;

		default:
			MY_FAULT("invalid set of  size");
			break;
	}
}





//this takes the 2 bit size form
//ie
//0 = 8
//1 = 16
//2 = 32
//3 is reserved
//
static inline int32_t imm3_size_solution(uint8_t immediate, uint8_t size)
{
	size &= 0x3;
	immediate &= 0x7;

	//basically imm3 * size_in_bytes
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t output = immediate * size_in_bytes;

	return output;
}

// Stage writes here. The common writeback checks destination conflicts.
static inline void stage_register(ZLX_EMU__CPU_output_t *output, uint8_t reg, uint32_t value)
{
	output->use_destination = true;
	output->use_destination_1 = true;
	output->destination_1 = reg;
	output->destination_1_data = value;
}

#endif
