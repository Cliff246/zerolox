#ifndef ZLX_EMU_DEVICE_HEADER
#define ZLX_EMU_DEVICE_HEADER

#include <stdint.h>
#include <stdbool.h>

typedef enum ZLX_EMU_device_type
{
	ZLX_EMU_device_type_invalid,
	ZLX_EMU_device_type_memory,
	ZLX_EMU_device_type_nic,
	ZLX_EMU_device_type_display,
}ZLX_EMU_device_type_t;

typedef struct ZLX_EMU_Device_tag
{
	ZLX_EMU_device_type_t type;
	uint32_t id;
	void *p__device;
}ZLX_EMU_Device_tag_t;




typedef struct ZLX_EMU_Device ZLX_EMU_Device_t;

typedef uint8_t (*ZLX_EMU_load_Device_t)(ZLX_EMU_Device_tag_t device, uint32_t address);
typedef bool (*ZLX_EMU_store_Device_t)(ZLX_EMU_Device_tag_t device, uint32_t address, uint8_t value);
typedef void (*ZLX_EMU_update_Device_t)(ZLX_EMU_Device_tag_t device);
typedef void (*ZLX_EMU_free_Device_t)(ZLX_EMU_Device_tag_t device);

struct ZLX_EMU_Device
{
	ZLX_EMU_Device_tag_t tag;
	ZLX_EMU_load_Device_t fn__load8;
	ZLX_EMU_store_Device_t fn__store8;
	ZLX_EMU_update_Device_t fn__update;
	ZLX_EMU_free_Device_t fn__free;
};

typedef struct ZLX_EMU_Device_page
{
	uint32_t size_before;
	uint32_t address_start;
	uint32_t address_stop;
	uint32_t id;

}ZLX_EMU_Device_page_t;

typedef struct ZLX_EMU_Device_table
{
	uint32_t devices;
	uint32_t pages;
	ZLX_EMU_Device_t *pa__devices;
	ZLX_EMU_Device_page_t *pa__pages;
}ZLX_EMU_Device_table_t;

ZLX_EMU_Device_table_t *ZLX_EMU_init_Device_table(void);
ZLX_EMU_Device_t *ZLX_EMU_find_Device_table(ZLX_EMU_Device_table_t *table, uint32_t address, uint32_t size, uint32_t *offset);
bool ZLX_EMU_map_Device_table(ZLX_EMU_Device_table_t *table, ZLX_EMU_Device_page_t page);
uint32_t ZLX_EMU_add_Device_table(ZLX_EMU_Device_table_t *table, ZLX_EMU_Device_t device);

void ZLX_EMU_update_Device_table(ZLX_EMU_Device_table_t *table);
void ZLX_EMU_free_Device_table(ZLX_EMU_Device_table_t *table);


#endif
