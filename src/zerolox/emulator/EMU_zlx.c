#include "EMU_Context.h"
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool parse_unsigned(const char *_text, uint64_t *_value)
{
	char *end;
	errno = 0;
	*_value = strtoull(_text, &end, 10);
	return !errno && _text[0] != '-' && end != _text && *end == '\0';
}

int main(int _argc, char *_argv[])
{
	if (_argc > 5)
	{
		fprintf(stderr, "Usage: %s [image.bin [instruction_limit [generation [r32|r64]]]]\n", _argv[0]);
		return EXIT_FAILURE;
	}

	uint64_t limit = UINT64_MAX;
	if (_argc >= 3 && !parse_unsigned(_argv[2], &limit))
	{
		fprintf(stderr, "Invalid instruction limit\n");
		return EXIT_FAILURE;
	}

	uint64_t generation = 1;
	if (_argc >= 4 && (!parse_unsigned(_argv[3], &generation) || generation > UINT_MAX))
	{
		fprintf(stderr, "Invalid processor generation\n");
		return EXIT_FAILURE;
	}

	ZLX_ISA_mode_t mode = ZLX_ISA_mode_r32;
	if (_argc >= 5)
	{
		if (strcmp(_argv[4], "r64") == 0)
		{
			mode = ZLX_ISA_mode_r64;
		}
		else if (strcmp(_argv[4], "r32") != 0)
		{
			fprintf(stderr, "Invalid ISA mode\n");
			return EXIT_FAILURE;
		}
	}

	ZLX_EMU_Context_t *context = ZLX_EMU_init_version_Context((unsigned)generation, mode);
	ZLX_EMU_load_file_Context(context, _argc > 1 ? _argv[1] : "image.bin");

	for (uint64_t step = 0; step < limit; ++step)
	{
		ZLX_EMU_step_Context(context);
	}

	ZLX_EMU__CPU_t *cpu = context->p__machine->p__cpu;
	printf("pc=%" PRIu32 "\n", ZLX_EMU_get_pc__CPU(cpu));

	for (unsigned i = 0; i < 32; ++i)
	{
		printf("r%u=%" PRIu32 "\n", i, ZLX_EMU_get_register__CPU(cpu, i));
	}

	ZLX_EMU_free_Context(context);
	return EXIT_SUCCESS;
}
