// Run compiled programs on the upstream Zerolox C CPU, with a RAM-only bus.
#include "EMU_Machine.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t ram[1<<20],rom_copy[65536],input_copy[65536];
static const uint32_t code_base=0x30000, global_base=0x60000, frame_base=0x70000, stack_top=0x90000, exit_pc=0xffffe;
uint8_t ZLX_EMU_load8_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){(void)m;assert(a<sizeof ram);return ram[a];}
uint16_t ZLX_EMU_load16_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){return ZLX_EMU_load8_bus_Machine(m,a)|(uint16_t)ZLX_EMU_load8_bus_Machine(m,a+1)<<8;}
uint32_t ZLX_EMU_load32_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a){return ZLX_EMU_load16_bus_Machine(m,a)|(uint32_t)ZLX_EMU_load16_bus_Machine(m,a+2)<<16;}
bool ZLX_EMU_store8_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint8_t v){(void)m;assert(a<sizeof ram);ram[a]=v;return true;}
bool ZLX_EMU_store16_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint16_t v){return ZLX_EMU_store8_bus_Machine(m,a,v)&&ZLX_EMU_store8_bus_Machine(m,a+1,v>>8);}
bool ZLX_EMU_store32_bus_Machine(ZLX_EMU_Machine_t *m,uint32_t a,uint32_t v){return ZLX_EMU_store16_bus_Machine(m,a,v)&&ZLX_EMU_store16_bus_Machine(m,a+2,v>>16);}
int main(int argc,char **argv)
{
	if(argc!=4 && argc!=5) { fprintf(stderr,"usage: %s compiler.bin source output.bin [capacity]\n",argv[0]);return 1; }
	const uint32_t rom=0x10000, input=0x20000, output=0x40000;
	unsigned capacity=argc==5?(unsigned)strtoul(argv[4],0,0):65534;
	assert(capacity<=65534);
	FILE *f=fopen(argv[1],"rb");assert(f);
	unsigned len=fread(ram+rom,1,65536,f);assert(len && fgetc(f)==EOF);fclose(f);
	f=fopen(argv[2],"rb");assert(f);
	unsigned inputlen=fread(ram+input,1,65535,f);assert(fgetc(f)==EOF);fclose(f);
	memcpy(rom_copy,ram+rom,len);
	memcpy(input_copy,ram+input,inputlen+1);
	memset(ram+global_base-16,0xab,16);
	memset(ram+global_base+4058,0xab,16);
	memset(ram+output-16,0xbc,16);
	ZLX_EMU__CPU_t cpu={0};ZLX_EMU_Machine_t m={.p__cpu=&cpu};
	ZLX_EMU_store32_bus_Machine(&m,global_base,input);
	ZLX_EMU_store32_bus_Machine(&m,global_base+4,output);
	ZLX_EMU_store16_bus_Machine(&m,global_base+8,capacity);
	memset(ram+output,0xcd,65536);
	ZLX_EMU_set_regiser__CPU(&cpu,2,stack_top);
	ZLX_EMU_set_regiser__CPU(&cpu,3,exit_pc);
	ZLX_EMU_set_regiser__CPU(&cpu,21,global_base);
	ZLX_EMU_set_regiser__CPU(&cpu,22,frame_base);
	ZLX_EMU_set_regiser__CPU(&cpu,23,0);
	cpu.program_counter=rom;
	unsigned steps=0,max_eval=0,max_frame=0;
	while(cpu.program_counter!=exit_pc)
	{
		assert(++steps<100000000);
		if(cpu.program_counter<rom||cpu.program_counter>=rom+len)
		{
			fprintf(stderr,"PC %x outside compiler at step %u\n",cpu.program_counter,steps);return 1;
		}
		ZLX_ISA_Parcel_t p[8];ZLX_ISA_Instruction_t in;int k=0,ok=0;
		for(int i=0;i<8;i++)p[i].parcel=ZLX_EMU_load16_bus_Machine(&m,cpu.program_counter+2*i);
		for(int i=0;i<8;i++)if(ZLX_ISA_decode_instruction(&in,p,&k,i)){ok=1;break;}
		assert(ok);
		ZLX_EMU__CPU_output_t res=in.type==ZLX_ISA_instruction_type_minor?
			ZLX_EMU_minor_execution(&m,in.u__minor):ZLX_EMU_major_execution(&m,in.u__major);
		ZLX_EMU_solve__CPU(&cpu,res,k);
		uint32_t sp=ZLX_EMU_get_register__CPU(&cpu,2),fs=ZLX_EMU_get_register__CPU(&cpu,22);
		assert(sp<=stack_top&&sp>=stack_top-4096);
		assert(fs>=frame_base&&fs<frame_base+65536);
		if(stack_top-sp>max_eval)max_eval=stack_top-sp;
		if(fs-frame_base>max_frame)max_frame=fs-frame_base;
	}
	assert(ZLX_EMU_get_register__CPU(&cpu,2)==stack_top);
	assert(ZLX_EMU_get_register__CPU(&cpu,22)==frame_base);
	assert(ZLX_EMU_get_register__CPU(&cpu,23)==0);
	unsigned bytes=ZLX_EMU_load16_bus_Machine(&m,global_base+10);
	unsigned status=ZLX_EMU_load16_bus_Machine(&m,global_base+12);
	unsigned globals=ZLX_EMU_load16_bus_Machine(&m,global_base+14);
	assert(memcmp(rom_copy,ram+rom,len)==0);
	assert(memcmp(input_copy,ram+input,inputlen+1)==0);
	for(unsigned i=0;i<16;i++)
	{
		assert(ram[global_base-16+i]==0xab);
		assert(ram[global_base+4058+i]==0xab);
		assert(ram[output-16+i]==0xbc);
	}
	for(unsigned i=capacity;i<65536;i++)assert(ram[output+i]==0xcd);
	printf("Native compiler ROM %u bytes, %u source bytes -> %u code bytes, status=%u; %u compiler instructions; %u evaluation stack bytes; %u frame bytes; program globals %u\n",len,inputlen,bytes,status,steps,max_eval,max_frame,globals);
	if(status)
	{
		uint32_t pos=ZLX_EMU_load32_bus_Machine(&m,global_base+22);
		unsigned toklen=ZLX_EMU_load16_bus_Machine(&m,global_base+26);
		fprintf(stderr,"Native status %u at source offset %u token '%.*s'\n",status,pos-input,toklen,ram+pos);
		return 1;
	}
	assert(bytes<=capacity);
	f=fopen(argv[3],"wb");assert(f);
	assert(fwrite(ram+output,1,bytes,f)==bytes);fclose(f);
	return 0;
}
