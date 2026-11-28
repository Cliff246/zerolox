// Zerolox-1 integer core. All bus addresses are byte addresses of aligned words.
module zlx1
(
    input wire clk,
    input wire reset,
    output wire bus_valid,
    input wire bus_ready,
    output wire bus_fetch,
    output wire bus_write,
    output wire [19:0] bus_addr,
    output wire [1:0] bus_byte_enable,
    output wire [15:0] bus_write_data,
    input wire [15:0] bus_read_data,
    output reg fault,
    output wire retire_valid,
    output wire [31:0] retire_pc,
    output wire [31:0] retire_next_pc
);
    `include "zlx1_control.vh"

    localparam [4:0]
        RESET_REGS = 0, IDLE = 1, READ_MOVE = 2, READ_LEFT = 3, RUN = 4,
        WRITE_MOVE = 5, SIGN_SHIFT = 6, TARGET = 7, ITER_UPDATE = 8,
        STACK_SETUP = 9, STACK_ITEM = 10, MEMORY = 11, MEMORY_DONE = 12,
        WRITE_SP = 13, WRITE_LINK = 14, RETURN_COPY = 15, FINISH = 16,
        FAULT_WAIT = 17;

    reg [4:0] state;
    reg [4:0] reset_register;
    // z0 is hardwired. AC has its own read path and shares the write port.
    reg [31:0] accumulator;
    reg [4:0] read_reg, write_reg;
    reg [31:0] write_value;
    wire [31:0] gpr_value;
    zlx1_register_file register_file
    (
        .clk(clk),
        .read_address(read_reg),
        .read_data(gpr_value),
        .write_enable(!reset && write_reg >= SP),
        .write_address(write_reg),
        .write_data(write_value)
    );
    wire [31:0] read_value = read_reg == Z0 ? 32'b0 :
                             read_reg == AC ? accumulator : gpr_value;

    // Fetch assembles complete instructions for the decode stage.
    reg [31:0] fetch_pc;
    reg [15:0] fetch_first, fetch_second, fetch_third;
    reg [1:0] fetch_index, fetch_length;
    reg fetch_full, fetch_bad, fetch_wait, fetch_half;
    reg [7:0] fetch_low;
    wire [20:0] parcel_addr = {1'b0, fetch_pc[19:0]} + {18'b0, fetch_index, 1'b0};
    wire fetch_in_range = fetch_pc[31:20] == 0 && parcel_addr < 21'hfffff;
    wire [19:1] fetch_word = parcel_addr[19:1] + {{18{1'b0}}, fetch_half};
    wire [15:0] fetched_parcel = fetch_half ? {bus_read_data[7:0], fetch_low} : bus_read_data;
    wire [1:0] first_length;
    zlx1_length length_decode(fetched_parcel, first_length);

    wire [4:0] decoded_op, decoded_left, decoded_right, decoded_dst;
    wire [4:0] decoded_move_from, decoded_move_to;
    wire [3:0] decoded_fn;
    wire [31:0] decoded_imm;
    wire decoded_imm_right, decoded_pc_left;
    wire [5:0] decoded_widths;
    zlx1_decode decoder
    (
        .first(fetch_first),
        .second(fetch_second),
        .third(fetch_third),
        .operation(decoded_op),
        .alu_function(decoded_fn),
        .left_reg(decoded_left),
        .right_reg(decoded_right),
        .destination(decoded_dst),
        .move_from(decoded_move_from),
        .move_to(decoded_move_to),
        .immediate(decoded_imm),
        .immediate_right(decoded_imm_right),
        .pc_left(decoded_pc_left),
        .widths(decoded_widths)
    );

    // The execution stage owns the register file until all writes are complete.
    reg [4:0] x_op, x_left, x_right, x_dst, x_move_from, x_move_to;
    reg [3:0] x_fn;
    reg [31:0] x_pc, immediate_or_target;
    wire [31:0] x_imm = immediate_or_target;
    reg [1:0] x_length;
    reg x_imm_right, x_pc_left;
    reg [5:0] x_widths;
    // These latches are reused once execute no longer needs the operands.
    reg [31:0] left_or_memory, extra_value;
    wire [31:0] mem_value = left_or_memory;
    wire [31:0] left_latch = left_or_memory;
    reg redirect, wrote_memory, iterator_taken;
    wire [20:0] stack_cursor = extra_value[20:0];
    reg [1:0] stack_index;

    reg [19:0] mem_addr;
    reg [2:0] mem_left;
    reg [1:0] mem_offset;
    reg mem_store;
    reg pending_update;

    function [2:0] byte_count;
        input [1:0] width;
        begin
            case (width)
                0: byte_count = 3'd1;
                1: byte_count = 3'd2;
                2: byte_count = 3'd4;
                default: byte_count = 3'd0;
            endcase
        end
    endfunction

    function in_memory;
        input [31:0] address;
        input [2:0] bytes;
        begin
            in_memory = address[31:20] == 0 &&
                        (bytes == 1 || (bytes == 2 && address[19:0] != 20'hfffff) ||
                         (bytes == 4 && address[19:0] <= 20'hffffc));
        end
    endfunction

    wire [2:0] width_a = byte_count(x_widths[1:0]);
    wire [2:0] width_b = byte_count(x_widths[3:2]);
    wire [2:0] width_c = byte_count(x_widths[5:4]);
    wire stack_push = x_op == OP_PUSH || x_op == OP_PUSH3 ||
                      x_op == OP_CALL || x_op == OP_JCALL;
    wire stack_triplet = x_op == OP_PUSH3 || x_op == OP_POP3;
    wire stack_link = x_op == OP_CALL || x_op == OP_JCALL;
    wire [3:0] stack_total = stack_triplet ?
                            {1'b0, width_a} + {1'b0, width_b} + {1'b0, width_c} :
                            (stack_link || x_op == OP_RET) ? 4'd4 : {1'b0, width_a};
    wire [2:0] stack_width = stack_triplet ?
                            (stack_index == 0 ? width_a : stack_index == 1 ? width_b : width_c) :
                            stack_total[2:0];
    wire [4:0] stack_reg = stack_link || x_op == OP_RET ? RP :
                           !stack_triplet ? x_dst :
                           stack_index == 0 ? x_left : stack_index == 1 ? x_right : x_dst;
    wire stack_last = !stack_triplet || stack_index == (stack_push ? 2'd2 : 2'd0);

    wire mem_word = !mem_addr[0] && mem_left >= 2;
    wire [1:0] beat_bytes = mem_word ? 2'd2 : 2'd1;
    wire [15:0] read_beat = mem_word ? bus_read_data :
                           {8'b0, mem_addr[0] ? bus_read_data[15:8] : bus_read_data[7:0]};
    reg [31:0] assembled_load;
    always @*
    begin
        assembled_load = mem_value;
        case (mem_offset)
            0:
            begin
                assembled_load[7:0] = read_beat[7:0];
                if (mem_word) assembled_load[15:8] = read_beat[15:8];
            end
            1:
            begin
                assembled_load[15:8] = read_beat[7:0];
                if (mem_word) assembled_load[23:16] = read_beat[15:8];
            end
            2: assembled_load[31:16] = read_beat;
            3: assembled_load[31:24] = read_beat[7:0];
        endcase
    end

    wire data_request = state == MEMORY && !fetch_wait;
    wire fetch_request = fetch_wait ||
                         (!discard_fetch && !fetch_full && fetch_in_range && state != MEMORY &&
                          state != FAULT_WAIT && state != RESET_REGS);
    assign bus_valid = !reset && !fault && (data_request || fetch_request);
    assign bus_fetch = !data_request;
    assign bus_write = data_request && mem_store;
    assign bus_addr = data_request ? {mem_addr[19:1], 1'b0} : {fetch_word, 1'b0};
    assign bus_byte_enable = data_request && !mem_word ?
                            (mem_addr[0] ? 2'b10 : 2'b01) : 2'b11;
    assign bus_write_data = !bus_write ? 16'b0 :
                            mem_addr[0] ? {mem_value[7:0], 8'b0} : mem_value[15:0];

    wire left_from_move = x_move_to != Z0 && x_left == x_move_to;
    wire right_from_move = x_move_to != Z0 && x_right == x_move_to;
    wire [31:0] left_value = x_pc_left ? x_pc : left_from_move ? extra_value :
                            x_left == Z0 ? 32'b0 : x_left == AC ? accumulator : left_latch;
    wire [31:0] fallthrough = x_pc + {29'b0, x_length, 1'b0};
    wire post_access = x_op == OP_POST_LOAD || x_op == OP_POST_STORE;
    wire stack_access = x_op == OP_PUSH || x_op == OP_POP || stack_triplet ||
                        stack_link || x_op == OP_RET;
    wire [31:0] data_address = post_access ? left_value : alu_result;
    wire [4:0] sign_shift = 5'b0 - x_imm[4:0];

    reg [31:0] alu_left, alu_right;
    reg [3:0] alu_select;
    reg [31:0] alu_result;
    wire subtract = (alu_select >= ALU_SUB && alu_select <= ALU_GEU);
    // The two low bits produce the carry-in for subtraction.
    wire [33:0] augmented_sum = {1'b0, alu_left, subtract} +
                                {1'b0, (alu_right ^ {32{subtract}}), subtract};
    wire [32:0] sum = augmented_sum[33:1];
    wire signed_less = alu_left[31] != alu_right[31] ? alu_left[31] : sum[31];

    function [31:0] reverse_bits;
        input [31:0] value;
        integer bit_index;
        begin
            for (bit_index = 0; bit_index < 32; bit_index = bit_index + 1)
                reverse_bits[bit_index] = value[31 - bit_index];
        end
    endfunction

    // Reversing the input and output lets the left shifts share the right shifter.
    wire shift_left = alu_select == ALU_SLL;
    wire shift_sign = alu_select == ALU_SRA && alu_left[31];
    wire [31:0] shift_input = shift_left ? reverse_bits(alu_left) : alu_left;
    wire [32:0] shifted = $signed({shift_sign, shift_input}) >>> alu_right[4:0];

    always @*
    begin
        alu_left = left_value;
        alu_right = x_imm_right ? x_imm : right_from_move ? extra_value : read_value;
        alu_select = x_fn;
        case (state)
            RUN:
                case (x_op)
                    OP_LOAD, OP_STORE, OP_POST_LOAD, OP_POST_STORE:
                    begin
                        alu_right = x_imm;
                        alu_select = ALU_ADD;
                    end
                    OP_EXTB: alu_select = ALU_SRL;
                    OP_SEXT:
                    begin
                        alu_right = {27'b0, sign_shift};
                        alu_select = ALU_SLL;
                    end
                    default: begin end
                endcase
            SIGN_SHIFT:
            begin
                alu_left = left_latch;
                alu_right = {27'b0, sign_shift};
                alu_select = ALU_SRA;
            end
            TARGET:
            begin
                alu_left = x_pc;
                alu_right = x_imm;
                alu_select = ALU_ADD;
            end
            ITER_UPDATE:
            begin
                alu_right = 32'd1;
                alu_select = x_widths[0] ? ALU_SUB : ALU_ADD;
            end
            STACK_SETUP:
            begin
                alu_left = read_value;
                alu_right = {28'b0, stack_total};
                alu_select = stack_push ? ALU_SUB : ALU_ADD;
            end
            STACK_ITEM:
            begin
                alu_left = {11'b0, stack_cursor};
                alu_right = {29'b0, stack_width};
                alu_select = stack_push ? ALU_SUB : ALU_ADD;
            end
            default: begin end
        endcase
    end

    always @*
    begin
        case (alu_select)
            ALU_ADD, ALU_SUB: alu_result = sum[31:0];
            ALU_EQ: alu_result = {31'b0, sum[31:0] == 0};
            ALU_NE: alu_result = {31'b0, sum[31:0] != 0};
            ALU_LT: alu_result = {31'b0, signed_less};
            ALU_GE: alu_result = {31'b0, !signed_less};
            ALU_LTU: alu_result = {31'b0, !sum[32]};
            ALU_GEU: alu_result = {31'b0, sum[32]};
            ALU_AND: alu_result = alu_left & alu_right;
            ALU_OR: alu_result = alu_left | alu_right;
            ALU_XOR: alu_result = alu_left ^ alu_right;
            ALU_ANDN: alu_result = alu_left & ~alu_right;
            ALU_SLL: alu_result = reverse_bits(shifted[31:0]);
            ALU_SRL, ALU_SRA: alu_result = shifted[31:0];
            ALU_PASS: alu_result = alu_right;
        endcase
    end

    wire simple_retire = state == RUN &&
                         ((x_op == OP_ALU && x_move_to == Z0) ||
                          x_op == OP_EXTB || (x_op == OP_BRANCH && !alu_result[0]));
    wire flush_fetch = redirect || wrote_memory;
    assign retire_valid = !reset && !fault && (simple_retire || state == SIGN_SHIFT ||
                          (state == FINISH && (!flush_fetch || !fetch_wait)));
    assign retire_pc = x_pc;
    assign retire_next_pc = redirect ? immediate_or_target : fallthrough;
    wire discard_fetch = retire_valid && flush_fetch;
    wire issue = fetch_full && !fault &&
                 (state == IDLE || (retire_valid && !flush_fetch));

    always @*
    begin
        read_reg = x_right;
        case (state)
            READ_MOVE: read_reg = x_move_from;
            READ_LEFT: read_reg = x_left;
            STACK_SETUP: read_reg = SP;
            STACK_ITEM: read_reg = stack_reg;
            default: begin end
        endcase
    end

    always @*
    begin
        write_reg = Z0;
        write_value = alu_result;
        if (!fault)
            case (state)
                RESET_REGS:
                begin
                    write_reg = reset_register;
                    write_value = 0;
                end
                RUN:
                    if (x_op == OP_ALU || x_op == OP_EXTB)
                    begin
                        write_reg = x_dst;
                        if (x_op == OP_EXTB) write_value = {31'b0, alu_result[0]};
                    end
                SIGN_SHIFT, ITER_UPDATE: write_reg = x_dst;
                WRITE_MOVE:
                begin
                    write_reg = x_move_to;
                    write_value = extra_value;
                end
                MEMORY_DONE:
                    if (!mem_store)
                    begin
                        write_reg = stack_access ? stack_reg : x_dst;
                        write_value = mem_value;
                    end
                WRITE_SP:
                begin
                    write_reg = SP;
                    write_value = {11'b0, stack_cursor};
                end
                WRITE_LINK:
                begin
                    write_reg = RP;
                    write_value = fallthrough;
                end
                RETURN_COPY:
                begin
                    write_reg = x_dst;
                    write_value = accumulator;
                end
                FINISH:
                    if (pending_update && retire_valid)
                    begin
                        write_reg = x_left;
                        write_value = extra_value;
                    end
                default: begin end
            endcase
    end

    always @(posedge clk)
    begin
        if (reset) accumulator <= 0;
        else if (write_reg == AC) accumulator <= write_value;
    end

    always @(posedge clk)
    begin
        if (reset)
        begin
            fetch_pc <= 0;
            fetch_index <= 0;
            fetch_full <= 0;
            fetch_bad <= 0;
            fetch_wait <= 0;
            fetch_half <= 0;
        end
        else if (discard_fetch || issue)
        begin
            fetch_pc <= discard_fetch ? retire_next_pc :
                        fetch_pc + {29'b0, fetch_length, 1'b0};
            fetch_full <= 0;
            fetch_bad <= 0;
            fetch_index <= 0;
            fetch_wait <= 0;
            fetch_half <= 0;
        end
        else if (!fault && state != FAULT_WAIT && !fetch_full && !fetch_in_range)
        begin
            fetch_bad <= 1;
            fetch_full <= 1;
        end
        else if (bus_valid && bus_fetch)
        begin
            fetch_wait <= !bus_ready;
            if (bus_ready)
            begin
                fetch_half <= parcel_addr[0] && !fetch_half;
                if (parcel_addr[0] && !fetch_half)
                    fetch_low <= bus_read_data[15:8];
                else
                begin
                    case (fetch_index)
                        0:
                        begin
                            fetch_first <= fetched_parcel;
                            fetch_length <= first_length;
                            fetch_bad <= first_length == 0;
                            fetch_full <= first_length <= 1;
                        end
                        1:
                        begin
                            fetch_second <= fetched_parcel;
                            fetch_full <= fetch_length == 2;
                        end
                        2:
                        begin
                            fetch_third <= fetched_parcel;
                            fetch_full <= 1;
                        end
                        default: begin end
                    endcase
                    fetch_index <= fetch_index + 1'b1;
                end
            end
        end
    end

    always @(posedge clk)
    begin
        if (reset)
        begin
            state <= RESET_REGS;
            reset_register <= SP;
            fault <= 0;
            x_pc <= 0;
            x_length <= 0;
            redirect <= 0;
        end
        else if (issue)
        begin
            x_pc <= fetch_pc;
            x_length <= fetch_length;
            x_op <= decoded_op;
            x_fn <= decoded_fn;
            x_left <= decoded_left;
            x_right <= decoded_right;
            x_dst <= decoded_dst;
            x_move_from <= decoded_move_from;
            x_move_to <= decoded_move_to;
            immediate_or_target <= decoded_imm;
            x_imm_right <= decoded_imm_right;
            x_pc_left <= decoded_pc_left;
            x_widths <= decoded_widths;
            redirect <= 0;
            wrote_memory <= 0;
            pending_update <= 0;

            if (fetch_bad || decoded_op == OP_FAULT)
                state <= FAULT_WAIT;
            else if (decoded_move_to != Z0)
                state <= READ_MOVE;
            else if (decoded_left > AC && !decoded_pc_left)
                state <= READ_LEFT;
            else
                state <= RUN;
        end
        else if (!fault)
            case (state)
                RESET_REGS:
                begin
                    reset_register <= reset_register + 1'b1;
                    if (reset_register == 31) state <= IDLE;
                end
                IDLE: begin end
                READ_MOVE:
                begin
                    extra_value <= read_value;
                    state <= x_left > AC && !left_from_move ? READ_LEFT : RUN;
                end
                READ_LEFT:
                begin
                    left_or_memory <= read_value;
                    state <= RUN;
                end
                RUN:
                    case (x_op)
                        OP_ALU: state <= x_move_to == Z0 ? IDLE : WRITE_MOVE;
                        OP_EXTB: state <= IDLE;
                        OP_SEXT:
                        begin
                            left_or_memory <= alu_result;
                            state <= SIGN_SHIFT;
                        end
                        OP_BRANCH: state <= alu_result[0] ? TARGET : IDLE;
                        OP_LINK, OP_CALL: state <= TARGET;
                        OP_ITER:
                        begin
                            iterator_taken <= alu_result[0];
                            state <= ITER_UPDATE;
                        end
                        OP_JUMP, OP_JLINK, OP_JCALL, OP_RET:
                        begin
                            if (left_value[0] && x_op != OP_RET)
                                state <= FAULT_WAIT;
                            else
                            begin
                                redirect <= 1;
                                immediate_or_target <= left_value;
                                case (x_op)
                                    OP_JUMP: state <= FINISH;
                                    OP_JLINK: state <= WRITE_LINK;
                                    default: state <= STACK_SETUP;
                                endcase
                            end
                        end
                        OP_PUSH, OP_POP, OP_PUSH3, OP_POP3: state <= STACK_SETUP;
                        OP_LOAD, OP_STORE, OP_POST_LOAD, OP_POST_STORE:
                        begin
                            if (!in_memory(data_address, width_a))
                                state <= FAULT_WAIT;
                            else
                            begin
                                mem_addr <= data_address[19:0];
                                mem_store <= x_op == OP_STORE || x_op == OP_POST_STORE;
                                left_or_memory <= (x_op == OP_STORE || x_op == OP_POST_STORE) ?
                                             read_value : 32'b0;
                                mem_left <= width_a;
                                mem_offset <= 0;
                                extra_value <= alu_result;
                                pending_update <= post_access;
                                state <= MEMORY;
                            end
                        end
                        default: state <= FAULT_WAIT;
                    endcase
                WRITE_MOVE: state <= FINISH;
                SIGN_SHIFT: state <= IDLE;
                ITER_UPDATE: state <= iterator_taken ? TARGET : FINISH;
                TARGET:
                begin
                    redirect <= 1;
                    immediate_or_target <= alu_result;
                    case (x_op)
                        OP_CALL: state <= STACK_SETUP;
                        OP_LINK: state <= WRITE_LINK;
                        default: state <= FINISH;
                    endcase
                end
                STACK_SETUP:
                begin
                    // Check the entire stack access before making any bus writes.
                    if (read_value > 32'h100000 ||
                        (stack_push ? read_value < {28'b0, stack_total} : alu_result > 32'h100000))
                        state <= FAULT_WAIT;
                    else
                    begin
                        extra_value <= {11'b0, read_value[20:0]};
                        stack_index <= stack_triplet && !stack_push ? 2'd2 : 2'd0;
                        state <= STACK_ITEM;
                    end
                end
                STACK_ITEM:
                begin
                    extra_value <= {11'b0, alu_result[20:0]};
                    mem_addr <= stack_push ? alu_result[19:0] : stack_cursor[19:0];
                    mem_left <= stack_width;
                    mem_offset <= 0;
                    mem_store <= stack_push;
                    left_or_memory <= stack_push ? read_value : 32'b0;
                    state <= MEMORY;
                end
                MEMORY:
                    if (data_request && bus_ready)
                    begin
                        left_or_memory <= mem_store ?
                                     (mem_word ? {16'b0, mem_value[31:16]} :
                                                 {8'b0, mem_value[31:8]}) : assembled_load;
                        mem_addr <= mem_addr + {18'b0, beat_bytes};
                        mem_left <= mem_left - {1'b0, beat_bytes};
                        mem_offset <= mem_offset + beat_bytes;
                        if (mem_left == {1'b0, beat_bytes})
                            state <= MEMORY_DONE;
                    end
                MEMORY_DONE:
                begin
                    if (mem_store) wrote_memory <= 1;
                    if (!stack_access)
                        state <= FINISH;
                    else if (stack_last)
                        state <= WRITE_SP;
                    else
                    begin
                        stack_index <= stack_push ? stack_index + 1'b1 : stack_index - 1'b1;
                        state <= STACK_ITEM;
                    end
                end
                WRITE_SP:
                    if (stack_link) state <= WRITE_LINK;
                    else if (x_op == OP_RET) state <= RETURN_COPY;
                    else state <= FINISH;
                WRITE_LINK, RETURN_COPY: state <= FINISH;
                FINISH: if (retire_valid) state <= IDLE;
                FAULT_WAIT: if (!fetch_wait) fault <= 1;
                default: state <= FAULT_WAIT;
            endcase
    end
endmodule
