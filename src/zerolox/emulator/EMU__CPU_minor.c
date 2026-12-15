#include "EMU__CPU_internal.h"

//m.mov d1 s1
//d1 = s1
OPERATION(minor_move)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);


	output.use_destination = true;
	output.use_destination_1 = true;;
	output.destination_1 = paramaters.source_1;
	output.destination_1_data = data_1;

	return output;
}


//m.add
//ACC = r1 + r2
OPERATION(minor_add)
{
	OPERATION_SETUP;


	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);

	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	output.use_destination = true;
	output.use_destination_1 = true;

	output.destination_1 = ZLX_ISA_register_identifier_accumulator;
   	output.destination_1_data =	data_1 + data_2;


	return output;
}


//m.adda r1, r2
//r1 = ACC + r2
OPERATION(minor_adda)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	output.use_destination = true;
	output.use_destination_1 = true;

	output.destination_1 = paramaters.source_1;
	output.destination_1_data = data_1 + data_2;

	return output;

}


//m.lda.s
//acc = mem_s[r1 + imm3 * s]
OPERATION(minor_load_accumulator)
{

	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);

	uint32_t size = paramaters.imm2;

	//yes this is wasting compute
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t offset = paramaters.imm3;

	uint32_t temp = imm3_size_solution(offset, size);



	uint32_t address = data_1 + temp;

	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = address;

	uint64_t load = load_variable_size_data(memory, address, size_in_bytes);

	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_accumulator;
	output.destination_1_data = load;


	return output;
}

//m.sta.s r1
//mem_s[r1 + imm3 * s] = acc
OPERATION(minor_store_accumulator)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	uint32_t size = paramaters.imm2;

	//yes this is wasting compute
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t offset = paramaters.imm3;

	uint32_t temp = imm3_size_solution(offset, size);



	uint32_t address = data_1 + temp;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = address;
	output.memory_value = data_2;


	store_variable_size_data(memory, address, data_2 ,size_in_bytes);




	return output;

}

//m.ald.s
//r1 = mem_s[acc + imm3 * s]
OPERATION(minor_accumulator_load)
{

	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	uint32_t size = paramaters.imm2;

	//yes this is wasting compute
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t offset = paramaters.imm3;

	uint32_t temp = imm3_size_solution(offset, size);



	uint32_t address = data_1 + temp;

	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = address;

	uint64_t load = load_variable_size_data(memory, address, size_in_bytes);

	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = paramaters.source_1;
	output.destination_1_data = load;


	return output;
}


//m.ast.s r1
//mem_s[acc - imm3 * s] = r1
OPERATION(minor_accumulator_store)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	uint32_t size = paramaters.imm2;

	//yes this is wasting compute
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t offset = paramaters.imm3;

	uint32_t temp = imm3_size_solution(offset, size);

	uint32_t address = data_2 + temp;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = address;
	output.memory_value = data_1;

	store_variable_size_data(memory, address, data_1 ,size_in_bytes);

	return output;


}
//m.ldsa.s imm8
//acc = mem_s[sp - imm8]
OPERATION(minor_load_stack_accumulator)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);

	uint32_t size = paramaters.imm2;
	uint8_t size_in_bytes = imm2_size_to_bytes(size);

	uint8_t offset = paramaters.imm8;

	uint32_t address = data_1 + offset;

	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = address;

	uint64_t load = load_variable_size_data(memory, address, size_in_bytes);

	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_accumulator;
	output.destination_1_data = load;


	return output;


}

//m.stsa.s imm8
//mem_size[sp - imm8] = acc
OPERATION(minor_store_stack_accumulator)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_stack_pointer);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	uint32_t size = paramaters.imm2;

	//yes this is wasting compute
	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	uint32_t offset = paramaters.imm8;


	uint32_t address = data_1 + offset;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = address;
	output.memory_value = data_2;

	store_variable_size_data(memory, address, data_2 ,size_in_bytes);

	return output;
}

OPERATION(minor_geta)
{
	OPERATION_SETUP;

	int32_t imm10 = MY_sign_extend32(paramaters.imm10, 10);

	output.use_destination = true;
	output.use_destination_1 = true;

	output.destination_1 = ZLX_ISA_register_identifier_accumulator;
   	output.destination_1_data =	imm10;

	return output;
}

//m.b imm10
//pc = signed(imm10) < 1
OPERATION(minor_branch)
{
	OPERATION_SETUP;

	int32_t pc = MY_sign_extend32(paramaters.imm10 << 1, 11);
	//set it to add
	output.pc_set_or_add = true;
	output.pc_changed = true;
	output.pc_displacement = pc;
	return output;
}


OPERATION(minor_branch_accumulator_equals_zero)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	int32_t pc = MY_sign_extend32(paramaters.imm10 << 1, 11);
	if(data_1 == 0)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}
	return output;
}

OPERATION(minor_branch_accumulator_not_equals_zero)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	int32_t pc = MY_sign_extend32(paramaters.imm10 << 1, 11);
	if(data_1 != 0)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}
	return output;
}
//this is fine, it's unsigned for char's
//m.get8 imm8
//t[0-3] = imm8
OPERATION(minor_get8)
{
	OPERATION_SETUP;

	uint8_t imm8 = paramaters.imm8;
	if(paramaters.imm2 > 3)
		MY_FAULT("fails");
	int register_id = paramaters.imm2 + 8;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = register_id;
	output.destination_1_data = imm8;
	return output;

}

//m.sub r1, r2
//acc = r1 - r2
OPERATION(minor_sub)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);
	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_2);

	output.use_destination = true;
	output.use_destination_1 = true;
	output.destination_1 = ZLX_ISA_register_identifier_accumulator;
	output.destination_1_data = (data_1) - data_2;
	return output;


}

OPERATION(minor_load_plus)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);

	uint32_t size = paramaters.imm2;

	uint32_t size_in_bytes = imm2_size_to_bytes(size);

	int32_t offset = MY_sign_extend32(paramaters.imm3, 3);
	if(paramaters.imm3 == 0)
		offset = 4;
	else if(paramaters.imm3 == 5)
		offset = 8;
	output.memory_operation = true;
	output.memory_load = true;
	output.memory_address = data_1;

	uint32_t load = load_variable_size_data(memory, data_1, size_in_bytes);


	output.memory_value = load;

	output.use_destination = true;
	output.use_destination_1 = true;
	output.use_destination_2 = true;

	uint32_t iterator_change = data_1 +  offset * size_in_bytes;

	output.destination_1 = paramaters.source_1;
	output.destination_1_data = iterator_change;

	output.destination_2 = ZLX_ISA_register_identifier_accumulator;
	output.destination_2_data = load;

	return output;

}

OPERATION(minor_store_plus)
{
	OPERATION_SETUP;

	uint32_t data_1 = ZLX_EMU_get_register__CPU(cpu, paramaters.source_1);

	uint32_t data_2 = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);

	uint32_t size = paramaters.imm2;

	uint32_t size_in_bytes = imm2_size_to_bytes(size);


	int32_t offset = MY_sign_extend32(paramaters.imm3, 3);
	if(paramaters.imm3 == 0)
		offset = 4;
	else if(paramaters.imm3 == 5)
		offset = 8;

	output.memory_operation = true;
	output.memory_store = true;
	output.memory_address = data_1;

	output.memory_value = data_2;
	store_variable_size_data(memory, data_1, data_2, size_in_bytes);



	output.use_destination = true;
	output.use_destination_1 = true;

	uint32_t iterator_change = data_1 +  offset * size_in_bytes;

	output.destination_1 = paramaters.source_1;
	output.destination_1_data = iterator_change;

	return output;
}

//this one is bad, it really should have the option to increment or decrement... cringe
//beqi
OPERATION(minor_branch_compare_iterator)
{
	OPERATION_SETUP;

	bool operation_type = paramaters.imm2 & 0x1;
	bool pull_type = paramaters.imm2 & 0x2;
	uint32_t iterator;
	uint32_t counter;
	if(pull_type == false)
	{
		iterator = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_iterator_x);
		counter = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_counter_x);
	}
	else
	{
		iterator = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_iterator_y);
		counter = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_counter_y);

	}
	//maybe
	int32_t pc = MY_sign_extend32(paramaters.imm8 << 1, 9);

	if(operation_type == false)
	{
		if(iterator == counter)
		{
			output.pc_set_or_add = true;
			output.pc_changed = true;
			output.pc_displacement = pc;

		}
	}
	else
	{
		if(iterator != counter)
		{
			output.pc_set_or_add = true;
			output.pc_changed = true;
			output.pc_displacement = pc;
		}
	}
	return output;
}


OPERATION(minor_branch_temporary_equal_accumulator)
{

	OPERATION_SETUP;
	uint32_t acc = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	if(paramaters.imm2 > 3)
		MY_FAULT("fails");
	int register_id = paramaters.imm2 + 8;
	uint32_t tmp = ZLX_EMU_get_register__CPU(cpu, register_id);

	int32_t pc = MY_sign_extend32(paramaters.imm8 << 1, 9);

	if(tmp == acc)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}
OPERATION(minor_branch_temporary_not_equal_accumulator)
{
	OPERATION_SETUP;
	uint32_t acc = ZLX_EMU_get_register__CPU(cpu, ZLX_ISA_register_identifier_accumulator);
	if(paramaters.imm2 > 3)
		MY_FAULT("fails");
	int register_id = paramaters.imm2 + 8;
	uint32_t tmp = ZLX_EMU_get_register__CPU(cpu, register_id);

	int32_t pc = MY_sign_extend32(paramaters.imm8 << 1, 9);

	if(tmp != acc)
	{
		output.pc_set_or_add = true;
		output.pc_changed = true;
		output.pc_displacement = pc;

	}

	return output;
}
static void stage_iterator_branch(ZLX_EMU__CPU_t *cpu, ZLX_EMU__CPU_parameters_t p,
	ZLX_EMU__CPU_output_t *output, bool branch_if_equal)
{
	bool y = p.imm2 & 2;
	uint8_t iter = y ? ZLX_ISA_register_identifier_iterator_y : ZLX_ISA_register_identifier_iterator_x;
	uint8_t counter = y ? ZLX_ISA_register_identifier_counter_y : ZLX_ISA_register_identifier_counter_x;
	uint32_t old = ZLX_EMU_get_register__CPU(cpu, iter);
	bool equal = old == ZLX_EMU_get_register__CPU(cpu, counter);

	stage_register(output, iter, (p.imm2 & 1) ? old - 1 : old + 1);
	output->pc_changed = equal == branch_if_equal;
	output->pc_set_or_add = true;
	output->pc_displacement = 2 * MY_sign_extend32(p.imm8, 8);
}

OPERATION(minor_bieqc_update)
{
	OPERATION_SETUP;
	stage_iterator_branch(cpu, paramaters, &output, true);
	return output;
}

OPERATION(minor_bineqc_update)
{
	OPERATION_SETUP;
	stage_iterator_branch(cpu, paramaters, &output, false);
	return output;
}

OPERATION(minor_blink10)
{
	OPERATION_SETUP;
	stage_register(&output, ZLX_ISA_register_identifier_return_pointer, add_pc_saturated(ZLX_EMU_get_pc__CPU(cpu), 2));
	output.pc_changed = true;
	output.pc_set_or_add = true;
	output.pc_displacement = 2 * MY_sign_extend32(paramaters.imm10, 10);
	return output;
}

OPERATION(minor_bcall10)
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
    output.destination_2_data = add_pc_saturated(ZLX_EMU_get_pc__CPU(cpu), 2);
    output.pc_changed = true;
    output.pc_set_or_add = true;
    output.pc_displacement = 2 * MY_sign_extend32(paramaters.imm10, 10);
    return output;
}

/* Paired moves read both operands before either destination is committed.
 * The common writeback rejects repeated nonzero destinations. */
static void stage_pair_move(ZLX_EMU__CPU_t *cpu, ZLX_EMU__CPU_output_t *output,
                            uint8_t d0, uint8_t d1, uint8_t s0, uint8_t s1)
{
    uint32_t v0 = ZLX_EMU_get_register__CPU(cpu, s0);
    uint32_t v1 = ZLX_EMU_get_register__CPU(cpu, s1);
    output->use_destination = true;
    output->use_destination_1 = true;
    output->use_destination_2 = true;
    output->destination_1 = d0;
    output->destination_1_data = v0;
    output->destination_2 = d1;
    output->destination_2_data = v1;
}

OPERATION(minor_mv01)
{
    OPERATION_SETUP;
    stage_pair_move(cpu, &output, ZLX_ISA_register_identifier_argument_0, ZLX_ISA_register_identifier_argument_1, paramaters.source_1, paramaters.source_2);
    return output;
}

OPERATION(minor_mv01r)
{
    OPERATION_SETUP;
    stage_pair_move(cpu, &output, paramaters.source_1, paramaters.source_2, ZLX_ISA_register_identifier_argument_0, ZLX_ISA_register_identifier_argument_1);
    return output;
}

OPERATION(minor_icx)
{
    OPERATION_SETUP;
    stage_pair_move(cpu, &output, ZLX_ISA_register_identifier_iterator_x, ZLX_ISA_register_identifier_counter_x, paramaters.source_1, paramaters.source_2);
    return output;
}

OPERATION(minor_icy)
{
    OPERATION_SETUP;
    stage_pair_move(cpu, &output, ZLX_ISA_register_identifier_iterator_y, ZLX_ISA_register_identifier_counter_y, paramaters.source_1, paramaters.source_2);
    return output;
}

static const ZLX_EMU__CPU_operation_t minor_operations[ZLX_ISA_minor_operation_count] =
{
	[ZLX_ISA_minor_operation_blink10] = minor_blink10,
	[ZLX_ISA_minor_operation_mv01] = minor_mv01,
	[ZLX_ISA_minor_operation_mv01r] = minor_mv01r,
	[ZLX_ISA_minor_operation_icx] = minor_icx,
	[ZLX_ISA_minor_operation_icy] = minor_icy,
	[ZLX_ISA_minor_operation_bcall10] = minor_bcall10,
	[ZLX_ISA_minor_operation_bieqc_update] = minor_bieqc_update,
	[ZLX_ISA_minor_operation_bineqc_update] = minor_bineqc_update,
	[ZLX_ISA_minor_operation_mv] = minor_move,
	[ZLX_ISA_minor_operation_add] = minor_add,
	[ZLX_ISA_minor_operation_adda] = minor_adda,
	[ZLX_ISA_minor_operation_sub] = minor_sub,
	[ZLX_ISA_minor_operation_geta] = minor_geta,
	[ZLX_ISA_minor_operation_get8] = minor_get8,
	[ZLX_ISA_minor_operation_b10] = minor_branch,
	[ZLX_ISA_minor_operation_baeqz] = minor_branch_accumulator_equals_zero,
	[ZLX_ISA_minor_operation_baneqz] = minor_branch_accumulator_not_equals_zero,
	[ZLX_ISA_minor_operation_lda] = minor_load_accumulator,
	[ZLX_ISA_minor_operation_ald] = minor_accumulator_load,
	[ZLX_ISA_minor_operation_sta] = minor_store_accumulator,
	[ZLX_ISA_minor_operation_ast] = minor_accumulator_store,
	[ZLX_ISA_minor_operation_ldsa] = minor_load_stack_accumulator,
	[ZLX_ISA_minor_operation_stsa] = minor_store_stack_accumulator,
	[ZLX_ISA_minor_operation_ld_plus] = minor_load_plus,
	[ZLX_ISA_minor_operation_st_plus] = minor_store_plus,
	[ZLX_ISA_minor_operation_bieqc] = minor_branch_compare_iterator,
	[ZLX_ISA_minor_operation_btneqa] = minor_branch_temporary_not_equal_accumulator,
	[ZLX_ISA_minor_operation_bteqa] = minor_branch_temporary_equal_accumulator,
};

/*
 *	[ZLX_ISA_minor_operation_mv] = minor_move,
	[ZLX_ISA_Minor_operation_swap] = minor_swap,
	[ZLX_ISA_minor_operation_add] = minor_add,
	[ZLX_ISA_minor_operation_adda] = minor_adda,
	[ZLX_ISA_minor_operation_sub] = minor_sub,
	[ZLX_ISA_Minor_operation_addi] = minor_addi,
	[ZLX_ISA_minor_operation_geta] = minor_geta,
	[ZLX_ISA_minor_operation_get8] = minor_get8,
	[ZLX_ISA_minor_operation_b10] = minor_branch,
	[ZLX_ISA_minor_operation_baeqz] = minor_branch_accumulator_equals_zero,
	[ZLX_ISA_minor_operation_baneqz] = minor_branch_accumulator_not_equals_zero,
	[ZLX_ISA_minor_operation_lda] = minor_load_accumulator,
	[ZLX_ISA_minor_operation_ald] = minor_accumulator_load,
	[ZLX_ISA_minor_operation_sta] = minor_store_accumulator,
	[ZLX_ISA_minor_operation_ast] = minor_accumulator_store,
	[ZLX_ISA_minor_operation_ldsa] = minor_load_stack_accumulator,
	[ZLX_ISA_minor_operation_stsa] = minor_store_stack_accumulator,

 */


ZLX_EMU__CPU_output_t ZLX_EMU_minor_execution(ZLX_EMU_Machine_t *machine, ZLX_ISA_Minor_t minor)
{
	if (!ZLX_EMU_is_opcode_available__CPU(machine->p__cpu,
		ZLX_ISA_instruction_type_minor, minor.operation))
	{
		MY_FAULT("instruction not introduced in selected ISA");
	}

	ZLX_EMU__CPU_parameters_t parameters = {0};
	if ((unsigned)minor.operation >= ZLX_ISA_minor_operation_count ||
	    !minor_operations[minor.operation] ||
	    minor.type != ZLX_ISA_Minor_operation_formats[minor.operation])
		MY_FAULT("invalid minor opcode or operand format");

	switch (minor.type)
	{
		case ZLX_ISA_minor_format_type_55:
			parameters.imm5 = minor.u__format_55.a5;
			parameters.source_1 = minor.u__format_55.a5;
			parameters.source_2 = minor.u__format_55.b5;
			break;
		case ZLX_ISA_minor_format_type_532:
			parameters.imm2 = minor.u__format_532.width;
			parameters.imm3 = minor.u__format_532.selector;
			parameters.source_1 = minor.u__format_532.reg;
			break;
		case ZLX_ISA_minor_format_type_82:
			parameters.imm2 = minor.u__format_82.selector;
			parameters.imm8 = minor.u__format_82.payload;
			break;
		case ZLX_ISA_minor_format_type_a:
			parameters.imm10 = minor.u__format_a.aa;
			break;
		default:
			MY_FAULT("unsupported minor operand format");
	}
	return minor_operations[minor.operation](machine, parameters);
}
