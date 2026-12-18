#include "EMU_Device.h"
#include "MY_commons.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

ZLX_EMU_Device_table_t *ZLX_EMU_init_Device_table(void)
{
	ZLX_EMU_Device_table_t *table = calloc(1, sizeof(ZLX_EMU_Device_table_t));
	if(!table)
		MY_FAULT("failed to init table");

	return table;
}



uint32_t ZLX_EMU_add_Device_table(ZLX_EMU_Device_table_t *table, ZLX_EMU_Device_t device)
{
	if(table->devices == UINT32_MAX)
		return UINT32_MAX;

	table->pa__devices = MY_realloc(table->pa__devices,(uint64_t)table->devices + 1,sizeof(ZLX_EMU_Device_t));

	device.tag.id = table->devices;
	table->pa__devices[table->devices++] = device;

	return device.tag.id;
}

bool ZLX_EMU_map_Device_table(ZLX_EMU_Device_table_t *table, ZLX_EMU_Device_page_t page)
{
	if(page.id >= table->devices || page.address_start > page.address_stop || table->pages == UINT32_MAX)
		return false;

	uint32_t pos = 0;

	while(pos < table->pages && table->pa__pages[pos].address_start < page.address_start)
		++pos;

	if(pos > 0 && table->pa__pages[pos - 1].address_stop >= page.address_start)
		return false;

	if(pos < table->pages && table->pa__pages[pos].address_start <= page.address_stop)
		return false;

	table->pa__pages = MY_realloc(table->pa__pages,(uint64_t)table->pages + 1,sizeof(ZLX_EMU_Device_page_t));

	if(pos < table->pages)
	{
		memmove(&table->pa__pages[pos + 1],&table->pa__pages[pos], (table->pages - pos) * sizeof(ZLX_EMU_Device_page_t));
	}

	table->pa__pages[pos] = page;
	++table->pages;

	uint64_t size = 0;

	for(uint32_t i = 0; i < table->pages; ++i)
	{
		ZLX_EMU_Device_page_t *mapped = &table->pa__pages[i];

		if(mapped->id == page.id)
		{
			mapped->size_before = (uint32_t)size;
			size += (uint64_t)mapped->address_stop - mapped->address_start + 1;
		}
	}

	return true;
}

ZLX_EMU_Device_t *ZLX_EMU_find_Device_table(ZLX_EMU_Device_table_t *table, uint32_t address, uint32_t size, uint32_t *offset)
{
	uint32_t low = 0;
	uint32_t high = table->pages;

	while(low < high)
	{
		uint32_t mid = low + (high - low) / 2;

		if(table->pa__pages[mid].address_start <= address)
			low = mid + 1;
		else
			high = mid;
	}

	if(low == 0)
		return NULL;

	ZLX_EMU_Device_page_t *page = &table->pa__pages[low - 1];



	if(size == 0 || address > page->address_stop || page->address_stop - address < size - 1)
		return NULL;

	if(offset)
		*offset = page->size_before + (address - page->address_start);

	return &table->pa__devices[page->id];
}

void ZLX_EMU_update_Device_table(ZLX_EMU_Device_table_t *table)
{
	for(uint32_t i = 0; i < table->devices; ++i)
	{
		ZLX_EMU_Device_t *device = &table->pa__devices[i];

		if(device->fn__update)
			device->fn__update(device->tag);
	}
}

void ZLX_EMU_free_Device_table(ZLX_EMU_Device_table_t *table)
{
	for(uint32_t i = 0; i < table->devices; ++i)
	{
		ZLX_EMU_Device_t *device = &table->pa__devices[i];

		if(device->fn__free)
			device->fn__free(device->tag);
	}

	free(table->pa__devices);
	free(table->pa__pages);
	free(table);
}

