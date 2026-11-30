#include "EMU_Memory.h"
#include "EMU_Machine.h"
#include <stdlib.h>
#include <MY_commons.h>
#include <string.h>



ZLX_EMU_Memory_t *ZLX_EMU_init_Memory(uint64_t _size)
{
	ZLX_EMU_Memory_t *memory = malloc(sizeof(ZLX_EMU_Memory_t));
	if(!memory)
		MY_FAULT("malloc failed");


	uint8_t *bytes = malloc(_size);
	if(!bytes)
		MY_FAULT("malloc failed");

	memory->ap__memory = bytes;
	memory->size = _size;
	memory->base = 0;
	return memory;
}



void ZLX_EMU_set_Memory(ZLX_EMU_Memory_t *_memory, char *_buffer, uint64_t _size)
{
	if(!_memory || !_buffer)
		MY_FAULT("bad arguments")

	if(_memory->size < _size)
		MY_FAULT("file is too big for memory");


	memcpy(_memory->ap__memory, _buffer, _size);

}


void ZLX_EMU_free_Memory(ZLX_EMU_Memory_t *_memory)
{
	free(_memory->ap__memory);
	free(_memory);
}


void ZLX_EMU_check_range_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t length)
{
	if (address < memory->base || length > memory->size ||
	    address - memory->base > memory->size - length ||
	    (length && length - 1 > UINT64_MAX - address))
		MY_FAULT("memory access outside mapped window");
}

static uint64_t read_bytes(ZLX_EMU_Memory_t *memory, uint64_t address, unsigned width)
{
	ZLX_EMU_check_range_Memory(memory, address, width);
	uint64_t offset = address - memory->base;
	uint64_t value = 0;
	for (unsigned i = 0; i < width; ++i)
		value |= (uint64_t)memory->ap__memory[offset + i] << (8 * i);
	return value;
}

static void write_bytes(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t value, unsigned width)
{
	ZLX_EMU_check_range_Memory(memory, address, width);
	uint64_t offset = address - memory->base;
	for (unsigned i = 0; i < width; ++i)
		memory->ap__memory[offset + i] = (uint8_t)(value >> (8 * i));
}

uint8_t ZLX_EMU_read_8_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint8_t)read_bytes(memory, address, 1);
}

uint16_t ZLX_EMU_read_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint16_t)read_bytes(memory, address, 2);
}

uint32_t ZLX_EMU_read_32_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint32_t)read_bytes(memory, address, 4);
}

uint64_t ZLX_EMU_read_64_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return read_bytes(memory, address, 8);
}

void ZLX_EMU_write_8_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint8_t value)
{
	write_bytes(memory, address, value, 1);
}

void ZLX_EMU_write_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint16_t value)
{
	write_bytes(memory, address, value, 2);
}

void ZLX_EMU_write_32_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint32_t value)
{
	write_bytes(memory, address, value, 4);
}

void ZLX_EMU_write_64_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t value)
{
	write_bytes(memory, address, value, 8);
}
