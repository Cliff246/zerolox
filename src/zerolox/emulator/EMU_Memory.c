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
	memory->r32_mappings = NULL;
	memory->r32_mapping_count = 0;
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


static const ZLX_EMU_R32Mapping_t *r32_mapping_at(const ZLX_EMU_Memory_t *memory,
                                                  uint64_t address)
{
	for (size_t i = 0; i < memory->r32_mapping_count; ++i)
	{
		const ZLX_EMU_R32Mapping_t *mapping = &memory->r32_mappings[i];
		if (address >= mapping->address && address - mapping->address < mapping->size)
			return mapping;
	}
	return NULL;
}

bool ZLX_EMU_can_access_Memory(const ZLX_EMU_Memory_t *memory, uint64_t address,
                             uint64_t length, unsigned permissions)
{
	if (!memory->r32_mappings)
		return address >= memory->base && length <= memory->size &&
		       address - memory->base <= memory->size - length &&
		       (!length || length - 1 <= UINT64_MAX - address);

	address = (uint32_t)address;
	if (length > (UINT64_C(1) << 32) - address)
		return false;
	while (length)
	{
		const ZLX_EMU_R32Mapping_t *mapping = r32_mapping_at(memory, address);
		if (!mapping || (mapping->permissions & permissions) != permissions)
			return false;
		uint64_t available = mapping->size - (address - mapping->address);
		uint64_t chunk = available < length ? available : length;
		address += chunk;
		length -= chunk;
	}
	return true;
}

void ZLX_EMU_check_range_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t length)
{
	if (!ZLX_EMU_can_access_Memory(memory, address, length, 0))
		MY_FAULT("memory access outside mapped window");
}

/* All bytes of the access have already been checked. */
static uint8_t *backing_byte(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	if (memory->r32_mappings)
	{
		const ZLX_EMU_R32Mapping_t *mapping = r32_mapping_at(memory, address);
		address = mapping->backing_address + (address - mapping->address);
	}
	return memory->ap__memory + (address - memory->base);
}

static uint64_t read_bytes(ZLX_EMU_Memory_t *memory, uint64_t address, unsigned width,
                          unsigned permissions)
{
	if (!ZLX_EMU_can_access_Memory(memory, address, width, permissions))
		MY_FAULT("memory access outside mapped window or without permission");
	if (memory->r32_mappings)
		address = (uint32_t)address;
	uint64_t value = 0;
	for (unsigned i = 0; i < width; ++i)
		value |= (uint64_t)*backing_byte(memory, address + i) << (8 * i);
	return value;
}

static void write_bytes(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t value, unsigned width)
{
	if (!ZLX_EMU_can_access_Memory(memory, address, width, ZLX_EMU_WRITE))
		MY_FAULT("memory access outside mapped window or without permission");
	if (memory->r32_mappings)
		address = (uint32_t)address;
	for (unsigned i = 0; i < width; ++i)
		*backing_byte(memory, address + i) = (uint8_t)(value >> (8 * i));
}

uint16_t ZLX_EMU_fetch_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint16_t)read_bytes(memory, address, 2, ZLX_EMU_EXECUTE);
}

uint8_t ZLX_EMU_read_8_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint8_t)read_bytes(memory, address, 1, ZLX_EMU_READ);
}

uint16_t ZLX_EMU_read_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint16_t)read_bytes(memory, address, 2, ZLX_EMU_READ);
}

uint32_t ZLX_EMU_read_32_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return (uint32_t)read_bytes(memory, address, 4, ZLX_EMU_READ);
}

uint64_t ZLX_EMU_read_64_Memory(ZLX_EMU_Memory_t *memory, uint64_t address)
{
	return read_bytes(memory, address, 8, ZLX_EMU_READ);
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
