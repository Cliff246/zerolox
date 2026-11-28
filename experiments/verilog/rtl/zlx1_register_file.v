// One asynchronous read and one synchronous write. The core handles z0 and AC.
module zlx1_register_file
(
    input wire clk,
    input wire [4:0] read_address,
    output wire [31:0] read_data,
    input wire write_enable,
    input wire [4:0] write_address,
    input wire [31:0] write_data
);
    reg [31:0] words [2:31];

    assign read_data = words[read_address];
    always @(posedge clk)
        if (write_enable) words[write_address] <= write_data;
endmodule
