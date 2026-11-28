// Internal decode-to-execute control encodings.
localparam [4:0]
    OP_FAULT = 0, OP_ALU = 1, OP_LOAD = 2, OP_STORE = 3,
    OP_POST_LOAD = 4, OP_POST_STORE = 5, OP_BRANCH = 6, OP_LINK = 7,
    OP_JUMP = 8, OP_JLINK = 9, OP_CALL = 10, OP_JCALL = 11,
    OP_RET = 12, OP_PUSH = 13, OP_POP = 14, OP_PUSH3 = 15,
    OP_POP3 = 16, OP_ITER = 17, OP_EXTB = 18, OP_SEXT = 19;

localparam [3:0]
    ALU_ADD = 0, ALU_SUB = 1, ALU_EQ = 2, ALU_NE = 3,
    ALU_LT = 4, ALU_GE = 5, ALU_LTU = 6, ALU_GEU = 7,
    ALU_AND = 8, ALU_OR = 9, ALU_XOR = 10, ALU_ANDN = 11,
    ALU_SLL = 12, ALU_SRL = 13, ALU_SRA = 14, ALU_PASS = 15;

localparam [4:0] Z0 = 0, AC = 1, SP = 2, RP = 3;
