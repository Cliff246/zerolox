#include "MY_commons.h"
#include "EMU_Context.h"
#include "EMU_Machine.h"
#include <stdlib.h>



ZLX_EMU_Context_t *ZLX_EMU_init_Context(void)
{
	return ZLX_EMU_init_nic_Context(NULL);
}

ZLX_EMU_Context_t *ZLX_EMU_init_nic_Context(const char *backend)
{
	ZLX_EMU_Context_t *context = malloc(sizeof(ZLX_EMU_Context_t));
	if(!context)
		MY_FAULT("malloc failed");
	ZLX_EMU_Machine_t *machine = ZLX_EMU_init_nic_Machine(backend);
	if(!machine)
		MY_FAULT("machine ptr null");
	context->p__machine = machine;
	return context;
}




void ZLX_EMU_load_file_Context(ZLX_EMU_Context_t *_context, char *_path)
{

	uint64_t size = 0;
	char *data = MY_read_file(_path, &size);

	ZLX_EMU_load_image_Machine(_context->p__machine, data, size);

	free(data);

}



void ZLX_EMU_step_Context(ZLX_EMU_Context_t *_context)
{
	ZLX_EMU_step_Machine(_context->p__machine);
}



void ZLX_EMU_free_Context(ZLX_EMU_Context_t *_context)
{
	ZLX_EMU_free_Machine(_context->p__machine);
	free(_context);
}

