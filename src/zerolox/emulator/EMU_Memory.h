#ifndef ZLX_EMU_MEMORY_HEADER
#define ZLX_EMU_MEMORY_HEADER

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

typedef struct ZLX_EMU_Machine ZLX_EMU_Machine_t;

enum {
	ZLX_EMU_READ = 1,
	ZLX_EMU_WRITE = 2,
	ZLX_EMU_EXECUTE = 4
};

typedef struct {
	uint32_t address;
	uint64_t backing_address;
	uint64_t size;
	unsigned permissions;
} ZLX_EMU_R32Mapping_t;

typedef struct ZLX_EMU_Memory
{
	uint8_t *ap__memory;

	uint64_t size;
	uint64_t base;
	const ZLX_EMU_R32Mapping_t *r32_mappings;
	size_t r32_mapping_count;

}ZLX_EMU_Memory_t;

ZLX_EMU_Memory_t *ZLX_EMU_init_Memory(uint64_t _size);

void ZLX_EMU_set_Memory(ZLX_EMU_Memory_t *_memory, char *_buffer, uint64_t _size);

void ZLX_EMU_free_Memory(ZLX_EMU_Memory_t *_memory);

void ZLX_EMU_check_range_Memory(ZLX_EMU_Memory_t *memory, uint64_t address, uint64_t length);
bool ZLX_EMU_can_access_Memory(const ZLX_EMU_Memory_t *memory, uint64_t address,
                             uint64_t length, unsigned permissions);
uint16_t ZLX_EMU_fetch_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t address);

uint8_t ZLX_EMU_read_8_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address);
uint16_t ZLX_EMU_read_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address);
uint32_t ZLX_EMU_read_32_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address);

uint64_t ZLX_EMU_read_64_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address);

void ZLX_EMU_write_8_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address, uint8_t _value);
void ZLX_EMU_write_16_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address, uint16_t _value);
void ZLX_EMU_write_32_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address, uint32_t _value);
void ZLX_EMU_write_64_Memory(ZLX_EMU_Memory_t *memory, uint64_t _address, uint64_t _value);

#endif
