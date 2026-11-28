module zlx1_decode
(
    input wire [15:0] first,
    input wire [15:0] second,
    input wire [15:0] third,
    output reg [4:0] operation,
    output reg [3:0] alu_function,
    output reg [4:0] left_reg,
    output reg [4:0] right_reg,
    output reg [4:0] destination,
    output reg [4:0] move_from,
    output reg [4:0] move_to,
    output reg [31:0] immediate,
    output reg immediate_right,
    output reg pc_left,
    output reg [5:0] widths
);
    `include "zlx1_control.vh"

    wire [4:0] field_a = first[10:6];
    wire [4:0] field_b = first[5:1];
    wire [1:0] minor_width = first[10:9];
    wire [2:0] minor_offset = first[8:6];
    wire [9:0] major = first[15:6];
    wire [10:0] imm11 = {second[15:11], second[10:6], second[0]};
    wire [8:0] imm9 = {second[15:11], second[8:6], second[0]};
    wire [31:0] displacement10 = {{21{first[10]}}, first[10:1], 1'b0};
    wire [31:0] displacement8 = {{23{first[8]}}, first[8:1], 1'b0};
    wire [31:0] displacement21 = {{10{first[5]}}, field_b, second, 1'b0};
    wire [31:0] magnitude = (field_a == 0) ? 32'd32 : {27'b0, field_a};
    wire [4:0] iterator_reg = {4'b0010, first[10]};
    wire [4:0] counter_reg = {4'b0011, first[10]};
    reg [31:0] offset;

    always @*
    begin
        operation = OP_FAULT;
        alu_function = ALU_ADD;
        left_reg = Z0;
        right_reg = Z0;
        destination = Z0;
        move_from = Z0;
        move_to = Z0;
        immediate = 0;
        immediate_right = 0;
        pc_left = 0;
        widths = 0;
        offset = 0;
        if (first[0])
        begin
            left_reg = field_a;
            right_reg = field_b;
            case (first[15:11])
                0, 1, 2, 3: // mv, add, adda, sub
                begin
                    operation = OP_ALU;
                    destination = first[12:11] == 0 || first[12:11] == 2 ? field_a : AC;
                    if (first[12:11] == 0) alu_function = ALU_PASS;
                    if (first[12:11] == 2) left_reg = AC;
                    if (first[12:11] == 3) alu_function = ALU_SUB;
                end
                4, 5: // geta, get8
                begin
                    operation = OP_ALU;
                    alu_function = ALU_PASS;
                    immediate_right = 1;
                    destination = first[11] ? {3'b010, minor_width} : AC;
                    immediate = first[11] ? {24'b0, first[8:1]} :
                                            {{22{first[10]}}, first[10:1]};
                end
                6, 7, 8, 25, 26: // b, baeqz, baneqz, blink10, bcall10
                begin
                    operation = OP_BRANCH;
                    left_reg = Z0;
                    right_reg = Z0;
                    alu_function = ALU_EQ;
                    immediate = displacement10;
                    case (first[15:11])
                        7: left_reg = AC;
                        8: begin left_reg = AC; alu_function = ALU_NE; end
                        25: operation = OP_LINK;
                        26: operation = OP_CALL;
                        default: begin end
                    endcase
                end
                9, 10, 11, 12, 13, 14, 15, 16:
                begin
                    widths[1:0] = minor_width;
                    offset = {29'b0, minor_offset};
                    case (first[15:11])
                        9:  begin operation = OP_LOAD; left_reg = field_b; destination = AC; end
                        10: begin operation = OP_LOAD; left_reg = AC; destination = field_b; end
                        11: begin operation = OP_STORE; left_reg = field_b; right_reg = AC; end
                        12: begin operation = OP_STORE; left_reg = AC; end
                        13: begin operation = OP_STORE; left_reg = SP; right_reg = AC; end
                        14: begin operation = OP_LOAD; left_reg = SP; destination = AC; end
                        15: begin operation = OP_POST_LOAD; left_reg = field_b; destination = AC; end
                        16: begin operation = OP_POST_STORE; left_reg = field_b; right_reg = AC; end
                        default: begin end
                    endcase
                    if (operation == OP_POST_LOAD || operation == OP_POST_STORE)
                        case (minor_offset)
                            0: offset = 32'd4;
                            5: offset = 32'd8;
                            default: offset = {{29{minor_offset[2]}}, minor_offset};
                        endcase
                    immediate = (first[15:11] == 13 || first[15:11] == 14) ?
                                {24'b0, first[8:1]} : offset << minor_width;
                    if (minor_width == 3 || (operation == OP_POST_LOAD && left_reg == AC))
                        operation = OP_FAULT;
                end
                17, 18, 19, 20, 21: // iterator and temporary branches
                begin
                    operation = OP_BRANCH;
                    immediate = displacement8;
                    case (first[15:11])
                        17, 20, 21:
                        begin
                            left_reg = iterator_reg;
                            right_reg = counter_reg;
                            alu_function = (first[15:11] == 17 ? first[9] : first[11]) ?
                                           ALU_NE : ALU_EQ;
                            if (first[15:11] != 17)
                            begin
                                operation = OP_ITER;
                                destination = iterator_reg;
                                // Reuse a control bit to encode iterator decrement.
                                widths[0] = first[9];
                            end
                        end
                        default:
                        begin
                            left_reg = AC;
                            right_reg = {3'b010, minor_width};
                            alu_function = first[11] ? ALU_NE : ALU_EQ;
                        end
                    endcase
                end
                default: begin end
            endcase
        end
        else if (first[15:11] >= 2 && first[15:11] <= 8)
        begin // Compact in-place arithmetic and small constants.
            operation = OP_ALU;
            left_reg = field_b;
            destination = field_b;
            immediate_right = 1;
            immediate = magnitude;
            case (first[15:11])
                3: alu_function = ALU_SUB;
                4: alu_function = ALU_SLL;
                5: alu_function = ALU_SRL;
                6: alu_function = ALU_SRA;
                7: alu_function = ALU_PASS;
                8: begin left_reg = Z0; alu_function = ALU_SUB; end
                default: begin end
            endcase
            if (field_a == 0 && (first[15:11] >= 4 && first[15:11] <= 6))
                operation = OP_FAULT;
        end
        else
        begin
            left_reg = field_b;
            right_reg = second[5:1];
            destination = second[5:1];
            case (major)
                0, 1: // ld, st
                begin
                    operation = major[0] ? OP_STORE : OP_LOAD;
                    widths[1:0] = second[10:9];
                    immediate = {{23{imm9[8]}}, imm9};
                    if (second[10:9] == 3) operation = OP_FAULT;
                end
                2, 3, 4, 6, 7, 8:
                begin
                    operation = major < 6 ? OP_PUSH : OP_POP;
                    widths[1:0] = major[1:0] - 2'd2;
                    destination = field_b;
                    if (operation == OP_POP && field_b == SP) operation = OP_FAULT;
                end
                10, 11:
                begin
                    operation = OP_ALU;
                    alu_function = ALU_PASS;
                    left_reg = Z0;
                    destination = field_b;
                    immediate_right = 1;
                    immediate = major[0] ? {second, third} : {16'b0, second};
                end
                12, 31, 32, 33, 34, 35, 36, 37, 52:
                begin
                    operation = OP_ALU;
                    immediate_right = 1;
                    immediate = {{21{imm11[10]}}, imm11};
                    case (major)
                        31: alu_function = ALU_SLL;
                        32: alu_function = ALU_SRL;
                        33: alu_function = ALU_SRA;
                        34: alu_function = ALU_XOR;
                        35: alu_function = ALU_AND;
                        36: alu_function = ALU_OR;
                        37: operation = imm11 >= 1 && imm11 <= 32 ? OP_SEXT : OP_FAULT;
                        52: operation = imm11 <= 31 ? OP_EXTB : OP_FAULT;
                        default: begin end
                    endcase
                end
                13, 14, 15, 16, 17, 18:
                begin
                    operation = OP_BRANCH;
                    immediate = {{20{imm11[10]}}, imm11, 1'b0};
                    case (major)
                        13: alu_function = ALU_NE;
                        14: alu_function = ALU_EQ;
                        15: alu_function = ALU_LT;
                        16: alu_function = ALU_GE;
                        17: alu_function = ALU_LTU;
                        18: alu_function = ALU_GEU;
                        default: begin end
                    endcase
                end
                19: operation = OP_JLINK;
                21: operation = OP_JCALL;
                22:
                begin
                    operation = field_b == SP || field_b == RP ? OP_FAULT : OP_RET;
                    left_reg = RP;
                    destination = field_b;
                end
                23, 24, 25, 26, 27, 28, 29, 30, 44, 45, 46, 47, 48, 49, 51:
                begin
                    operation = OP_ALU;
                    right_reg = second[5:1];
                    destination = second[15:11];
                    move_from = second[0] ? second[10:6] : AC;
                    move_to = second[0] ? AC : second[10:6];
                    case (major)
                        24: alu_function = ALU_SUB;
                        25: alu_function = ALU_SLL;
                        26: alu_function = ALU_SRL;
                        27: alu_function = ALU_SRA;
                        28: alu_function = ALU_XOR;
                        29: alu_function = ALU_OR;
                        30: alu_function = ALU_AND;
                        44: alu_function = ALU_LT;
                        45: alu_function = ALU_GE;
                        46: alu_function = ALU_LTU;
                        47: alu_function = ALU_GEU;
                        48: alu_function = ALU_EQ;
                        49: alu_function = ALU_NE;
                        51: alu_function = ALU_ANDN;
                        default: begin end
                    endcase
                    if (move_to != Z0 && move_to == destination) operation = OP_FAULT;
                end
                38, 39, 40, 41, 42, 43:
                begin
                    operation = OP_ALU;
                    right_reg = AC;
                    destination = major < 41 ? AC : field_b;
                    case (major)
                        38, 41: alu_function = ALU_AND;
                        39, 42: alu_function = ALU_XOR;
                        default: alu_function = ALU_OR;
                    endcase
                end
                50: operation = OP_JUMP;
                53, 54, 55:
                begin
                    operation = major == 53 ? OP_CALL : (major == 54 ? OP_LINK : OP_BRANCH);
                    immediate = displacement21;
                    left_reg = Z0;
                    right_reg = Z0;
                    alu_function = ALU_EQ;
                end
                56:
                begin
                    operation = OP_ALU;
                    destination = field_b;
                    right_reg = AC;
                    pc_left = 1;
                end
                57, 58:
                begin
                    operation = major[0] ? OP_PUSH3 : OP_POP3;
                    destination = second[10:6];
                    widths = {second[15:11], second[0]};
                    if (widths[1:0] == 3 || widths[3:2] == 3 || widths[5:4] == 3)
                        operation = OP_FAULT;
                    if (major == 58 &&
                        (left_reg == SP || right_reg == SP || destination == SP ||
                        (left_reg != Z0 && (left_reg == right_reg || left_reg == destination)) ||
                        (right_reg != Z0 && right_reg == destination)))
                        operation = OP_FAULT;
                end
                default: begin end
            endcase
        end
    end
endmodule
