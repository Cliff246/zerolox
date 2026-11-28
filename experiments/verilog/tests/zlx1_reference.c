/* Trace the existing C emulator without changing its machine model. */
#include "EMU_Machine.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static ZLX_EMU_Machine_t *machine;

static void trace_state(char event, uint32_t pc)
{
    printf("%c %08" PRIx32 " %08" PRIx32, event, pc, machine->p__cpu->program_counter);
    for (unsigned reg = 0; reg < 32; ++reg)
        printf(" %08" PRIx32, ZLX_EMU_get_register__CPU(machine->p__cpu, reg));
    putchar('\n');
}

static void trace_write(uint32_t address, uint32_t value, unsigned bytes)
{
    for (unsigned i = 0; i < bytes; ++i)
        printf("W %05" PRIx32 " %02" PRIx32 "\n", address + i, (value >> (8 * i)) & 255);
}

#define WRAP_WRITE(bits, type) \
    void __real_ZLX_EMU_write_##bits##_Memory(ZLX_EMU_Memory_t *, uint32_t, type); \
    void __wrap_ZLX_EMU_write_##bits##_Memory(ZLX_EMU_Memory_t *memory, uint32_t address, type value) \
    { \
        __real_ZLX_EMU_write_##bits##_Memory(memory, address, value); \
        trace_write(address, value, sizeof(value)); \
    }

WRAP_WRITE(8, uint8_t)
WRAP_WRITE(16, uint16_t)
WRAP_WRITE(32, uint32_t)

void __wrap_MY_fault(char *message, char *file, int line)
{
    fprintf(stderr, "%s:%d: %s\n", file, line, message);
    trace_state('F', machine->p__cpu->program_counter);
    exit(EXIT_SUCCESS);
}

void __wrap_MY_todo(char *file, int line)
{
    __wrap_MY_fault("reserved operation", file, line);
}

int main(int argc, char **argv)
{
    if (argc != 3) return EXIT_FAILURE;
    if (!strcmp(argv[1], "lengths"))
    {
        for (unsigned first = 0; first <= UINT16_MAX; ++first)
            printf("%u", ZLX_ISA_parcel_count(first));
        putchar('\n');
        return EXIT_SUCCESS;
    }
    FILE *file = fopen(argv[1], "rb");
    if (!file) return EXIT_FAILURE;
    machine = ZLX_EMU_init_Machine();
    memset(machine->p__memory->ap__memory, 0, machine->p__memory->size);
    fread(machine->p__memory->ap__memory, 1, machine->p__memory->size, file);
    if (ferror(file)) return EXIT_FAILURE;
    fclose(file);

    unsigned long steps = strtoul(argv[2], NULL, 10);
    for (unsigned long step = 0; step < steps; ++step)
    {
        uint32_t pc = machine->p__cpu->program_counter;
        ZLX_EMU_step_Machine(machine);
        trace_state('R', pc);
    }
    ZLX_EMU_free_Machine(machine);
    return EXIT_SUCCESS;
}
