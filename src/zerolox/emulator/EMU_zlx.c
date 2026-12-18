#include "EMU_Context.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char *argv[])
{
    char *args[3];
    int count = 0;
    const char *dump_path = NULL;

    for(int i = 1; i < argc; ++i)
    {
        if(strcmp(argv[i], "--dump-memory") == 0)
        {
            if(dump_path || i + 1 == argc || strncmp(argv[i + 1], "--", 2) == 0)
            {
                fprintf(stderr, "--dump-memory requires one output path\n");
                return EXIT_FAILURE;
            }
            dump_path = argv[++i];
        }
        else if(count < 3 && strncmp(argv[i], "--", 2) != 0)
            args[count++] = argv[i];
        else
        {
            fprintf(stderr, "Usage: %s [image.bin [instruction_limit [nic_backend]]] [--dump-memory path]\n", argv[0]);
            return EXIT_FAILURE;
        }
    }

    uint64_t limit = UINT64_MAX;
    if(count >= 2)
    {
        char *end;
        errno = 0;
        limit = strtoull(args[1], &end, 10);
        if(errno || args[1][0] == '-' || end == args[1] || *end != '\0')
        {
            fprintf(stderr, "Invalid instruction limit\n");
            return EXIT_FAILURE;
        }
    }

    ZLX_EMU_Context_t *context = ZLX_EMU_init_nic_Context(count >= 3 ? args[2] : NULL);
    ZLX_EMU_load_file_Context(context, count >= 1 ? args[0] : "image.bin");

    for(uint64_t step = 0; step < limit; ++step)
    {
        ZLX_EMU_step_Context(context);
    }

    ZLX_EMU__CPU_t *cpu = context->p__machine->p__cpu;
    printf("pc=%" PRIu32 "\n", ZLX_EMU_get_pc__CPU(cpu));

    for(unsigned i = 0; i < 32; ++i)
    {
        printf("r%u=%" PRIu32 "\n", i, ZLX_EMU_get_register__CPU(cpu, i));
    }

    int result = EXIT_SUCCESS;

    if(dump_path)
    {
        ZLX_EMU_Memory_t *memory = ZLX_EMU_get_memory_Machine(context->p__machine);
        FILE *file = fopen(dump_path, "wb");
        if(!file)
        {
            perror(dump_path);
            result = EXIT_FAILURE;
        }
        else
        {
            size_t written = fwrite(memory->ap__memory, 1, memory->size, file);
            int close_result = fclose(file);
            if(written != memory->size || close_result != 0)
            {
                fprintf(stderr, "Failed to write memory dump: %s\n", dump_path);
                result = EXIT_FAILURE;
            }
        }
    }

    ZLX_EMU_free_Context(context);
    return result;
}

