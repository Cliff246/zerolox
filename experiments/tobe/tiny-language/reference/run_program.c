// Run compiled programs on the upstream Zerolox C CPU, with a RAM-only bus.
#include "EMU_Machine.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t ram[1<<20];
static const uint32_t code_base=0x30000, global_base=0x60000, frame_base=0x70000, stack_top=0x90000, exit_pc=0xffffe;
uint8_t ZLX_EMU_load8_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){(void)m;assert(a<sizeof ram);return ram[a];}
uint16_t ZLX_EMU_load16_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){return ZLX_EMU_load8_bus_Machine(m,a)|(uint16_t)ZLX_EMU_load8_bus_Machine(m,a+1)<<8;}
uint32_t ZLX_EMU_load32_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){return ZLX_EMU_load16_bus_Machine(m,a)|(uint32_t)ZLX_EMU_load16_bus_Machine(m,a+2)<<16;}
bool ZLX_EMU_store8_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint8_t v){(void)m;assert(a<sizeof ram);ram[a]=v;return true;}
bool ZLX_EMU_store16_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint16_t v){return ZLX_EMU_store8_bus_Machine(m,a,v)&&ZLX_EMU_store8_bus_Machine(m,a+1,v>>8);}
bool ZLX_EMU_store32_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint32_t v){return ZLX_EMU_store16_bus_Machine(m,a,v)&&ZLX_EMU_store16_bus_Machine(m,a+2,v>>16);}
int main(int argc,char **argv)
{
	if(argc<2) return 1;
	FILE *f=fopen(argv[1],"rb");
	assert(f);
	unsigned len=fread(ram+code_base,1,65536,f);
	assert(len && fgetc(f)==EOF);fclose(f);
	memset(ram+stack_top-4096,0xaa,4096);
	ZLX_EMU__CPU_t cpu={0};ZLX_EMU_Machine_t m={.p__cpu=&cpu};
	ZLX_EMU_set_regiser__CPU(&cpu,2,stack_top);
	ZLX_EMU_set_regiser__CPU(&cpu,3,exit_pc);
	ZLX_EMU_set_regiser__CPU(&cpu,21,global_base);
	ZLX_EMU_set_regiser__CPU(&cpu,22,frame_base);
	ZLX_EMU_set_regiser__CPU(&cpu,23,0);
	cpu.program_counter=code_base;
	unsigned steps=0, max_eval=0, max_frame=0;
	while(cpu.program_counter!=exit_pc)
	{
		assert(++steps<2000000);
		if(cpu.program_counter<code_base||cpu.program_counter>=code_base+len)
		{
			fprintf(stderr,"PC %x outside code at step %u\n",cpu.program_counter,steps);return 1;
		}
		ZLX_ISA_Parcel_t p[8];ZLX_ISA_Instruction_t in;int k=0,ok=0;
		for(int i=0;i<8;i++)p[i].parcel=ZLX_EMU_load16_bus_Machine(&m,cpu.program_counter+2*i);
		for(int i=0;i<8;i++)if(ZLX_ISA_decode_instruction(&in,p,&k,i)){ok=1;break;}
		assert(ok);
		ZLX_EMU__CPU_output_t res=in.type==ZLX_ISA_instruction_type_minor?
			ZLX_EMU_minor_execution(&m,in.u__minor):ZLX_EMU_major_execution(&m,in.u__major);
		ZLX_EMU_solve__CPU(&cpu,res,k);
		uint32_t sp=ZLX_EMU_get_register__CPU(&cpu,2), fs=ZLX_EMU_get_register__CPU(&cpu,22);
		assert(sp<=stack_top&&sp>=stack_top-4096);
		assert(fs>=frame_base&&fs<frame_base+65536);
		if(stack_top-sp>max_eval)max_eval=stack_top-sp;
		if(fs-frame_base>max_frame)max_frame=fs-frame_base;
	}
	assert(ZLX_EMU_get_register__CPU(&cpu,2)==stack_top);
	assert(ZLX_EMU_get_register__CPU(&cpu,22)==frame_base);
	assert(ZLX_EMU_get_register__CPU(&cpu,23)==0);
	for(int i=2;i<argc;i++)
	{
		unsigned off,w;unsigned long value;
		assert(sscanf(argv[i],"%u:%u:%lu",&off,&w,&value)==3);
		uint32_t a=global_base+off;
		uint32_t actual=w==1?ram[a]:w==2?ZLX_EMU_load16_bus_Machine(&m,a):ZLX_EMU_load32_bus_Machine(&m,a);
		if(actual!=value) { fprintf(stderr,"offset %u width %u: expected %lu got %u\n",off,w,value,actual);return 1; }
	}
	printf("PASS %u instructions / %u code bytes / %u evaluation stack bytes / %u frame bytes\n",steps,len,max_eval,max_frame);
	return 0;
}
