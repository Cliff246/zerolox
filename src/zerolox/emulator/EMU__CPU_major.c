#include "EMU__CPU_internal.h"

//
//--------------------------------------------------------------------------------
//


//ld.s rd [rs,imm9]
//rd = mem_size[rs + signed(imm9)]
OPERATION(major_load)
{
	OPERATION_SETUP;
	//rs is in s1 and rd is s2
	//[opcode][s1][0] [i9{0:4}][size][i9{5:7}][source2][i9{8}]

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);

	uint32_t size = paramaters.imm2;

	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	int32_t offset = MY_sign_extend32(paramaters.imm9, 9);

	uint32_t address = data_1 + offset;

	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = address;

	uint64_t load = load_variable_size_data(memory, address, size_in_bytes);

	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = paramaters.source_2;
	output.destination_1_data = load;


	return output;

}

//st.s rs2 [rs1,imm9]
//mem_size[rs1 + signed(imm9)] = rs2
OPERATION(major_store)
{
	OPERATION_SETUP;
	//rs1 is in s1 and rs2 is s2
	//[opcode][s1][0] [i9{0:4}][size][i9{5:7}][source2][i9{8}]

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	uint32_t size = paramaters.imm2;

	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	int32_t offset = MY_sign_extend32(paramaters.imm9, 9);

	uint32_t address = data_1 + offset;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = address;
	output.memory_value = data_2;

	store_variable_size_data(memory, address, data_2, size_in_bytes);


	return output;

}
//push rs
//mem_8[--sp] = rs
OPERATION(major_push8)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);

	uint32_t stack_change = data_2 - 1;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = stack_change;
	output.memory_value = data_1;

	store_variable_size_data(memory, stack_change, data_1, 1);

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = stack_change;

	return output;
}
OPERATION(major_push16)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);

	uint32_t stack_change = data_2 - 2;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = stack_change;
	output.memory_value = data_1;

	store_variable_size_data(memory, stack_change, data_1, 2);

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = stack_change;

	return output;

}

OPERATION(major_push32)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);

	uint32_t stack_change = data_2 - 4;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = stack_change;
	output.memory_value = data_1;

	store_variable_size_data(memory, stack_change, data_1, 4);

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = stack_change;

	return output;

}

OPERATION(major_pop8)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);


	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = data_1;

	uint32_t load = load_variable_size_data(memory, data_1, 1);

	output.memory_value = load;


	output.use_destination = true;
	output.use_destination_1 = true;
	output.use_destination_2 = true;

	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = data_1 + 1;

	output.destination_2 = paramaters.source_1;
	output.destination_2_data = load;

	return output;
}

OPERATION(major_pop16)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);


	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = data_1;

	uint32_t load = load_variable_size_data(memory, data_1, 2);

	output.memory_value = load;


	output.use_destination = true;
	output.use_destination_1 = true;
	output.use_destination_2 = true;

	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = data_1 + 2;

	output.destination_2 = paramaters.source_1;
	output.destination_2_data = load;


	return output;

}

OPERATION(major_pop32)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);


	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = data_1;

	uint32_t load = load_variable_size_data(memory, data_1, 4);

	output.memory_value = load;


	output.use_destination = true;
	output.use_destination_1 = true;
	output.use_destination_2 = true;

	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = data_1 + 4;

	output.destination_2 = paramaters.source_1;
	output.destination_2_data = load;


	return output;

}


//addi rd rs1 imm
OPERATION(major_add_immediate)
{
	//[opcode][rs1][0] [i11{0:4}][i11{5:9}][rd][i11{10}]
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t change = MY_sign_extend32(paramaters.imm11, 11);


	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = paramaters.source_2;
	output.destination_1_data = data_1 + change;
	return output;
}

//r1 =
OPERATION(major_get16)
{

	OPERATION_SETUP;

	uint32_t set_to = paramaters.imm16;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = paramaters.source_1;
	output.destination_1_data = set_to;

	return output;
}

OPERATION(major_get32)
{
	OPERATION_SETUP;
	uint32_t set_to = paramaters.imm32;
	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = paramaters.source_1;
	output.destination_1_data = set_to;

	return output;
}


typedef struct {
	uint32_t left;
	uint32_t right;
} ultra_operands_t;

static ultra_operands_t stage_ultra_move(ZLX_EMU__CPU_t *cpu,
	ZLX_EMU__CPU_parameters_t p, ZLX_EMU__CPU_output_t *output)
{
	const uint8_t ac = ZLX_ISA_register_identifier_accumulator;
	uint8_t src = p.imm1_x ? p.source_4 : ac;
	uint8_t dst = p.imm1_x ? ac : p.source_4;
	uint32_t moved = ZLX_EMU_get_register__CPU(cpu, src);
	stage_register(output, dst, moved);
	output->use_destination_2 = true;
	output->destination_2 = p.source_3;

	// The ALU sees the move first. Writes to z0 are discarded.
	return (ultra_operands_t){
		.left = dst && dst == p.source_1 ? moved : ZLX_EMU_get_register__CPU(cpu, p.source_1),
		.right = dst && dst == p.source_2 ? moved : ZLX_EMU_get_register__CPU(cpu, p.source_2),
	};
}

OPERATION(major_add)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left + v.right;
	return output;
}

OPERATION(major_sub)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left - v.right;
	return output;
}

OPERATION(major_sll)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left << (v.right & 31);
	return output;
}

OPERATION(major_srl)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left >> (v.right & 31);
	return output;
}

OPERATION(major_sra)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = (int32_t)v.left >> (v.right & 31);
	return output;
}

OPERATION(major_xor)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left ^ v.right;
	return output;
}

OPERATION(major_or)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left | v.right;
	return output;
}

OPERATION(major_and)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left & v.right;
	return output;
}

OPERATION(major_andn)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left & ~v.right;
	return output;
}

OPERATION(major_clt)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = (int32_t)v.left < (int32_t)v.right;
	return output;
}

OPERATION(major_cge)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = (int32_t)v.left >= (int32_t)v.right;
	return output;
}

OPERATION(major_cltu)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left < v.right;
	return output;
}

OPERATION(major_cgeu)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left >= v.right;
	return output;
}

OPERATION(major_ceq)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left == v.right;
	return output;
}

OPERATION(major_cneq)
{
	OPERATION_SETUP;
	ultra_operands_t v = stage_ultra_move(cpu, paramaters, &output);
	output.destination_2_data = v.left != v.right;
	return output;
}

OPERATION(major_slli)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, value << (paramaters.imm11 & 31));
	return output;
}

OPERATION(major_srli)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, value >> (paramaters.imm11 & 31));
	return output;
}

OPERATION(major_srai)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, (int32_t)value >> (paramaters.imm11 & 31));
	return output;
}

OPERATION(major_andi)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, value & MY_sign_extend32(paramaters.imm11, 11));
	return output;
}

OPERATION(major_ori)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, value | MY_sign_extend32(paramaters.imm11, 11));
	return output;
}

OPERATION(major_xori)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, value ^ MY_sign_extend32(paramaters.imm11, 11));
	return output;
}

OPERATION(major_extb)
{
	OPERATION_SETUP;
	unsigned index = paramaters.imm11;
	if (index >= 32) MY_FAULT("extb index outside 0..31");
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	stage_register(&output, paramaters.source_2, (value >> index) & 1u);
	return output;
}

OPERATION(major_sext)
{
	OPERATION_SETUP;
	unsigned width = paramaters.imm11;
	if (width == 0 || width > 32) MY_FAULT("sext width outside 1..32");
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	if (width < 32)
		value = MY_sign_extend32(value & ((UINT32_C(1) << width) - 1), width);
	stage_register(&output, paramaters.source_2, value);
	return output;
}

OPERATION(major_anda)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, ZLX_ISA_register_identifier_accumulator, value & ac);
	return output;
}

OPERATION(major_aand)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, paramaters.source_1, value & ac);
	return output;
}

OPERATION(major_ora)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, ZLX_ISA_register_identifier_accumulator, value | ac);
	return output;
}

OPERATION(major_aor)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, paramaters.source_1, value | ac);
	return output;
}

OPERATION(major_xora)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, ZLX_ISA_register_identifier_accumulator, value ^ ac);
	return output;
}

OPERATION(major_axor)
{
	OPERATION_SETUP;
	uint32_t value = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	stage_register(&output, paramaters.source_1, value ^ ac);
	return output;
}

OPERATION(major_branch_equals)
{
	OPERATION_SETUP;


	uint32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 == rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}
	return output;
}


OPERATION(major_branch_not_equals)
{
	OPERATION_SETUP;
	uint32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 != rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}

OPERATION(major_branch_less_than)
{
	OPERATION_SETUP;
	int32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	int32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 < rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}

OPERATION(major_branch_greater_than_equals)
{
	OPERATION_SETUP;
	int32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	int32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 >= rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}


OPERATION(major_branch_less_than_unsigned)
{
	OPERATION_SETUP;
	uint32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 < rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}

OPERATION(major_branch_greater_than_equals_unsigned)
{
	OPERATION_SETUP;
	uint32_t rs1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t rs2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	int32_t pc = MY_sign_extend32(paramaters.imm11 << 1, 12);


	if(rs1 >= rs2)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}
	return output;

}

OPERATION(major_jump)
{
	OPERATION_SETUP;
	uint32_t target = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	if (target & 1)
		MY_FAULT("jump target must be parcel aligned");
	output.pc_set_or_add = false;
	output.pc_changed = true;
	output.pc_target = target;
	return output;
}

OPERATION(major_call)
{

	OPERATION_SETUP;

	uint32_t dest = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	if (dest & 1) MY_FAULT("jump target must be parcel aligned");
	uint32_t pc = ZLX_EMU_get_pc__CPU(cpu);


	output.pc_set_or_add = false;
	output.pc_changed = true;
	output.pc_target = dest;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_return_pointer ;
	output.destination_1_data = add_pc_saturated(pc, paramaters.instruction_size * 2);



	return output;
}

OPERATION(major_b21)
{
    OPERATION_SETUP;
    output.pc_changed = true;
    output.pc_set_or_add = true;
    output.pc_displacement = 2 * MY_sign_extend32(paramaters.imm32, 21);
    return output;
}

OPERATION(major_addpc)
{
    OPERATION_SETUP;
    uint32_t ac = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
    stage_register(&output, paramaters.source_1, ZLX_EMU_get_pc__CPU(cpu) + ac);
    return output;
}

OPERATION(major_blink21)
{
    OPERATION_SETUP;
    stage_register(&output, ZLX_ISA_register_identifier_return_pointer, add_pc_saturated(ZLX_EMU_get_pc__CPU(cpu), 4));
    output.pc_changed = true;
    output.pc_set_or_add = true;
    output.pc_displacement = 2 * MY_sign_extend32(paramaters.imm32, 21);
    return output;
}

OPERATION(major_bcall21)
{
    OPERATION_SETUP;
    uint32_t sp = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer) - return_pointer_slot_bytes;
    uint32_t old_rp = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_return_pointer);
    store_variable_size_data(memory, sp, old_rp, return_pointer_slot_bytes);
    output.memory_operation = true;
    output.memory_store = true;
    output.memory_address = sp;
    output.memory_value = old_rp;
    stage_register(&output, ZLX_ISA_register_identifier_stack_pointer, sp);
    output.use_destination_2 = true;
    output.destination_2 = ZLX_ISA_register_identifier_return_pointer;
    output.destination_2_data = add_pc_saturated(ZLX_EMU_get_pc__CPU(cpu), 4);
    output.pc_changed = true;
    output.pc_set_or_add = true;
    output.pc_displacement = 2 * MY_sign_extend32(paramaters.imm32, 21);
    return output;
}

OPERATION(major_callp)
{

	OPERATION_SETUP;

	uint32_t dest = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	if (dest & 1) MY_FAULT("jump target must be parcel aligned");
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);
	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_return_pointer);

	uint32_t pc = ZLX_EMU_get_pc__CPU(cpu);


	output.pc_set_or_add = false;
	output.pc_changed = true;
	output.pc_target = dest;

	output.use_destination = true;
	output.use_destination_2 = true;
	output.destination_2 = ZLX_ISA_register_identifier_return_pointer ;
	output.destination_2_data = add_pc_saturated(pc, paramaters.instruction_size * 2);


	uint32_t stack_change = data_2 - return_pointer_slot_bytes;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = stack_change;
	output.memory_value = data_1;

	store_variable_size_data(memory, stack_change, data_1, return_pointer_slot_bytes);

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = stack_change;

	return output;

}



OPERATION(major_returnp)
{
	OPERATION_SETUP;

	uint32_t rp = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_return_pointer);
	if (rp & 1) MY_FAULT("return target must be parcel aligned");

	output.pc_set_or_add = false;
	output.pc_changed = true;
	output.pc_target = rp;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);

	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = data_1;

	uint32_t load = load_variable_size_data(memory, data_1, return_pointer_slot_bytes);

	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.use_destination_2 = true;

	output.destination_1 = ZLX_ISA_register_identifier_stack_pointer;
	output.destination_1_data = data_1 + return_pointer_slot_bytes;


	uint32_t data = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	output.use_destination_3 = true;
	output.destination_3 = paramaters.source_1;
	output.destination_3_data = data;



	output.destination_2 = ZLX_ISA_register_identifier_return_pointer;
	output.destination_2_data = load;

	return output;




}


static void ZLX_ISA_get_stack_triplet_sizes(uint8_t size_codes, uint8_t sizes[3])
{
	for (unsigned i = 0; i < 3; ++i)
		sizes[i] = imm2_size_to_bytes((size_codes >> (2 * i)) & 3);
}

OPERATION(ZLX_ISA_execute_push3)
{
	OPERATION_SETUP;
	uint8_t sizes[3];
	ZLX_ISA_get_stack_triplet_sizes(paramaters.imm6, sizes);
	const uint8_t registers[] = {paramaters.source_1, paramaters.source_2, paramaters.source_3};
	const uint8_t total = sizes[0] + sizes[1] + sizes[2];
	uint32_t sp = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);
	if (sp < total || sp > memory->size)
		MY_FAULT("push3 stack range is outside memory");

	uint32_t value = 0;
	for (unsigned i = 0; i < 3; ++i)
	{
		value = ZLX_EMU_get_register__CPU(cpu, registers[i]);
		sp -= sizes[i];
		store_variable_size_data(memory, sp, value, sizes[i]);
	}
	stage_register(&output, ZLX_ISA_register_identifier_stack_pointer, sp);
	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = sp;
	output.memory_value = MY_cap_to_bytes(value, sizes[2]);
	return output;
}

OPERATION(ZLX_ISA_execute_pop3)
{
	OPERATION_SETUP;
	uint8_t sizes[3];
	ZLX_ISA_get_stack_triplet_sizes(paramaters.imm6, sizes);
	uint32_t sp = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);
	const uint64_t next_sp = (uint64_t)sp + sizes[0] + sizes[1] + sizes[2];
	if (next_sp > memory->size || next_sp > UINT32_MAX)
		MY_FAULT("pop3 stack range is outside memory");

	uint32_t value_3 = load_variable_size_data(memory, sp, sizes[2]);
	uint32_t value_2 = load_variable_size_data(memory, sp + sizes[2], sizes[1]);
	uint32_t value_1 = load_variable_size_data(memory, sp + sizes[2] + sizes[1], sizes[0]);

	stage_register(&output, ZLX_ISA_register_identifier_stack_pointer, next_sp);
	output.use_destination_2 = true;
	output.destination_2 = paramaters.source_1;
	output.destination_2_data = value_1;
	output.use_destination_3 = true;
	output.destination_3 = paramaters.source_2;
	output.destination_3_data = value_2;
	output.use_destination_4 = true;
	output.destination_4 = paramaters.source_3;
	output.destination_4_data = value_3;
	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = sp;
	output.memory_value = value_3;
	return output;
}



static const ZLX_EMU__CPU_operation_t major_operations[ZLX_ISA_major_operation_count] =
{
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_inc, major_add_immediate)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_dec, major_add_immediate)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shl, major_slli)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_shr, major_srli)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_sha, major_srai)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5p, major_add_immediate)
	FOR32A(ARRAY_ENTRY, ZLX_ISA_major_operation_get5n, major_add_immediate)
	[ZLX_ISA_major_operation_add] = major_add,
	[ZLX_ISA_major_operation_sub] = major_sub,
	[ZLX_ISA_major_operation_shll] = major_sll,
	[ZLX_ISA_major_operation_shrl] = major_srl,
	[ZLX_ISA_major_operation_shra] = major_sra,
	[ZLX_ISA_major_operation_xor] = major_xor,
	[ZLX_ISA_major_operation_or] = major_or,
	[ZLX_ISA_major_operation_and] = major_and,
	[ZLX_ISA_major_operation_andn] = major_andn,
	[ZLX_ISA_major_operation_clt] = major_clt,
	[ZLX_ISA_major_operation_cge] = major_cge,
	[ZLX_ISA_major_operation_cltu] = major_cltu,
	[ZLX_ISA_major_operation_cgeu] = major_cgeu,
	[ZLX_ISA_major_operation_ceq] = major_ceq,
	[ZLX_ISA_major_operation_cneq] = major_cneq,
	[ZLX_ISA_major_operation_shlli] = major_slli,
	[ZLX_ISA_major_operation_shrli] = major_srli,
	[ZLX_ISA_major_operation_shrai] = major_srai,
	[ZLX_ISA_major_operation_xori] = major_xori,
	[ZLX_ISA_major_operation_andi] = major_andi,
	[ZLX_ISA_major_operation_ori] = major_ori,
	[ZLX_ISA_major_operation_extb] = major_extb,
	[ZLX_ISA_major_operation_sext] = major_sext,
	[ZLX_ISA_major_operation_anda] = major_anda,
	[ZLX_ISA_major_operation_xora] = major_xora,
	[ZLX_ISA_major_operation_ora] = major_ora,
	[ZLX_ISA_major_operation_aand] = major_aand,
	[ZLX_ISA_major_operation_axor] = major_axor,
	[ZLX_ISA_major_operation_aor] = major_aor,
	[ZLX_ISA_major_operation_pop8] = major_pop8,
	[ZLX_ISA_major_operation_pop16] = major_pop16,
	[ZLX_ISA_major_operation_pop32] = major_pop32,
	[ZLX_ISA_major_operation_push8] = major_push8,
	[ZLX_ISA_major_operation_push16] = major_push16,
	[ZLX_ISA_major_operation_push32] = major_push32,
	[ZLX_ISA_major_operation_push3] = ZLX_ISA_execute_push3,
	[ZLX_ISA_major_operation_pop3] = ZLX_ISA_execute_pop3,
	[ZLX_ISA_major_operation_addi] = major_add_immediate,


	[ZLX_ISA_major_operation_ld] = major_load,
	[ZLX_ISA_major_operation_st] = major_store,
	[ZLX_ISA_major_operation_beq] = major_branch_equals,
	[ZLX_ISA_major_operation_bneq] = major_branch_not_equals,
	[ZLX_ISA_major_operation_blt] = major_branch_less_than,
	[ZLX_ISA_major_operation_bge] = major_branch_greater_than_equals,
	[ZLX_ISA_major_operation_bltu] = major_branch_less_than_unsigned,
	[ZLX_ISA_major_operation_bgeu] = major_branch_greater_than_equals_unsigned,
	[ZLX_ISA_major_operation_j] = major_jump,
	[ZLX_ISA_major_operation_jlink] = major_call,
	[ZLX_ISA_major_operation_jcall] = major_callp,
	[ZLX_ISA_major_operation_jret] = major_returnp,
	[ZLX_ISA_major_operation_bcall21] = major_bcall21,
	[ZLX_ISA_major_operation_blink21] = major_blink21,
	[ZLX_ISA_major_operation_b21] = major_b21,
	[ZLX_ISA_major_operation_addpc] = major_addpc,
	[ZLX_ISA_major_operation_get16] = major_get16,
	[ZLX_ISA_major_operation_get32] = major_get32


};

//exact decoder postions to very
ZLX_EMU__CPU_output_t ZLX_EMU_major_execution(ZLX_EMU_Machine_t *machine, ZLX_ISA_Major_t major)
{
	if (!ZLX_EMU_is_opcode_available__CPU(machine->p__cpu,
		ZLX_ISA_instruction_type_major, major.operation))
	{
		MY_FAULT("instruction not introduced in selected ISA");
	}

	ZLX_EMU__CPU_parameters_t parameters = {0};
	if ((unsigned)major.operation >= ZLX_ISA_major_operation_count ||
	    !ZLX_ISA_major_encoding[major.operation].valid ||
	    !major_operations[major.operation] ||
	    major.type != ZLX_ISA_Major_operation_formats[major.operation])
		MY_FAULT("invalid major opcode or operand format");

	parameters.instruction_size = ZLX_ISA_Major_operation_size[major.type];
	switch (major.type)
	{
		case ZLX_ISA_major_format_type_55:
		{
			/* Present compact forms to the existing immediate ALU handlers. */
			ZLX_ISA_major_encoding_t encoding = ZLX_ISA_major_encoding[major.operation];
			unsigned amount = encoding.index + 1;
			parameters.source_2 = major.u__format_55.b5;
			parameters.source_1 = parameters.source_2;
			if (encoding.family == ZLX_ISA_major_family_get5p ||
			    encoding.family == ZLX_ISA_major_family_get5n)
				parameters.source_1 = ZLX_ISA_register_identifier_zero;
			if (encoding.family == ZLX_ISA_major_family_dec ||
			    encoding.family == ZLX_ISA_major_family_get5n)
				amount = -amount;
			/* A compact full-width shift is a distinct decoded operation. */
			if (amount == 32 && (encoding.family == ZLX_ISA_major_family_shl ||
			    encoding.family == ZLX_ISA_major_family_shr ||
			    encoding.family == ZLX_ISA_major_family_sha))
			{
				ZLX_EMU__CPU_output_t output = {0};
				uint32_t value = ZLX_EMU_get_register__CPU(machine->p__cpu, parameters.source_1);
				stage_register(&output, parameters.source_2,
				               encoding.family == ZLX_ISA_major_family_sha &&
				               (value & UINT32_C(0x80000000)) ? UINT32_MAX : 0);
				return output;
			}
			parameters.imm11 = amount & 0x7ff;
			break;
		}
		case ZLX_ISA_major_format_type_5:
			parameters.source_1 = major.u__foramt_5.a5;
			break;
		case ZLX_ISA_major_format_type_5_5551:
			parameters.source_1 = major.u__format_5_5551.rs1;
			parameters.source_2 = major.u__format_5_5551.rs2;
			parameters.source_3 = major.u__format_5_5551.rd;
			parameters.source_4 = major.u__format_5_5551.move;
			parameters.imm1_x = major.u__format_5_5551.direction;
			break;
		case ZLX_ISA_major_format_type_5_556:
			parameters.source_1 = major.u__format_5_556.r1;
			parameters.source_2 = major.u__format_5_556.r2;
			parameters.source_3 = major.u__format_5_556.r3;
			parameters.imm6 = major.u__format_5_556.widths;
			break;
		case ZLX_ISA_major_format_type_5_529:
			parameters.source_1 = major.u__format_5_529.base;
			parameters.source_2 = major.u__format_5_529.reg;
			parameters.imm2 = major.u__format_5_529.width;
			parameters.imm9 = major.u__format_5_529.offset;
			break;
		case ZLX_ISA_major_format_type_5_5b:
			parameters.source_1 = major.u__format_5_5b.rs1;
			parameters.source_2 = major.u__format_5_5b.reg;
			parameters.imm11 = major.u__format_5_5b.immediate;
			break;
		case ZLX_ISA_major_format_type_5_g:
			parameters.source_1 = major.u__format_5_g.reg_or_high;
			parameters.imm16 = major.u__format_5_g.parcel2;
			parameters.imm32 = ((uint32_t)major.u__format_5_g.reg_or_high << 16) | major.u__format_5_g.parcel2;
			break;
		case ZLX_ISA_major_format_type_5_g_g:
			parameters.source_1 = major.u__format_5_g_g.rd;
			parameters.imm32 = ((uint32_t)major.u__format_5_g_g.parcel2 << 16) | major.u__format_5_g_g.parcel3;
			break;
		default:
			MY_FAULT("unsupported major operand format");
	}
	return major_operations[major.operation](machine, parameters);
}
