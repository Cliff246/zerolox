`timescale 1ns/1ps
module zlx1_tb;
    reg clk = 0;
    always #5 clk = !clk;
    reg reset = 1;
    wire valid, ready, fetch, write, fault, retire;
    wire [19:0] address;
    wire [1:0] lanes;
    wire [15:0] data_out;
    wire [31:0] pc, next_pc;
    reg [7:0] memory [0:1048575];
    wire [15:0] data_in = {memory[address + 20'd1], memory[address]};
    reg [15:0] random_state;
    integer steps, retired, cycle, wait_seed, file, loaded, i;
    reg [31:0] previous_pc = 0;
    reg stalled = 0;
    reg [39:0] previous_bus;
    wire [39:0] bus_pins = {fetch, write, address, lanes, data_out};
    reg [4095:0] image;
    reg [15:0] length_input;
    wire [1:0] length_output;
    zlx1_length length_check(length_input, length_output);

    assign ready = !wait_seed || random_state[1:0] != 0;

    zlx1 dut
    (
        clk, reset, valid, ready, fetch, write, address, lanes, data_out, data_in,
        fault, retire, pc, next_pc
    );

    task trace_state;
        input [7:0] event_type;
        input [31:0] old_pc, new_pc;
        integer index;
        begin
            $write("%c %08h %08h %08h %08h", event_type, old_pc, new_pc, 32'b0, dut.accumulator);
            for (index = 2; index < 32; index = index + 1)
                $write(" %08h", dut.register_file.words[index]);
            $display("");
        end
    endtask

    initial
    begin
        if (!$value$plusargs("image=%s", image) ||
            !$value$plusargs("steps=%d", steps) ||
            !$value$plusargs("wait_seed=%d", wait_seed)) $fatal(1, "Missing arguments");
        if ($test$plusargs("lengths"))
        begin
            // Testbench-only length input for an exhaustive comparison.
            for (i = 0; i < 65536; i = i + 1)
            begin
                length_input = i[15:0];
                #1;
                $write("%0d", length_output);
            end
            $display("");
            $finish;
        end
        else if ($test$plusargs("pc_limits"))
        begin
            // Exercise the architectural upper bound beyond the mapped bus window.
            force dut.state = dut.TARGET;
            force dut.x_pc = 32'hfffffffc;
            force dut.immediate_or_target = 32'd8;
            force dut.x_length = 2'd2;
            force dut.fetch_pc_words = 31'h7ffffffe;
            force dut.fetch_length = 2'd2;
            #1;
            if (dut.relative_target !== 32'hfffffffe ||
                dut.fallthrough !== 32'hfffffffe ||
                dut.fetch_advance_words !== 31'h7fffffff)
                $fatal(1, "PC overflow must saturate at the architectural limit");

            force dut.x_pc = 32'hfffffffe;
            force dut.immediate_or_target = 32'hfffffffc;
            #1;
            if (dut.relative_target !== 32'hfffffffa)
                $fatal(1, "In-range backward branch changed near the limit");
            force dut.x_pc = 0;
            #1;
            if (dut.relative_target !== 0)
                $fatal(1, "PC underflow must saturate at zero");
            $finish;
        end
        else
        begin
            for (i = 0; i < 1048576; i = i + 1) memory[i] = 0;
            file = $fopen(image, "rb");
            if (!file) $fatal(1, "Cannot open image");
            loaded = $fread(memory, file);
            $fclose(file);
            retired = 0;
            cycle = 0;
            random_state = wait_seed[15:0];
            repeat (2) @(negedge clk);
            reset = 0;
        end
    end

    always @(posedge clk)
        if (!reset)
        begin
            cycle = cycle + 1;
            if (cycle > 1000 + steps * 200) $fatal(1, "Simulation timeout");
            random_state <= {random_state[14:0], random_state[15] ^ random_state[13] ^
                             random_state[12] ^ random_state[10]};
            if (valid && fetch && (address[0] !== 1'b0 || lanes !== 2'b11 || write))
                $fatal(1, "Instruction fetch must read an aligned parcel");
            if (stalled && (!valid || bus_pins !== previous_bus))
                $fatal(1, "Bus changed before accepting a request");
            stalled <= valid && !ready;
            previous_bus <= bus_pins;

            if (valid && ready && write)
            begin
                if (lanes[0])
                begin
                    memory[address] <= data_out[7:0];
                    $display("W %05h %02h", address, data_out[7:0]);
                end
                if (lanes[1])
                begin
                    memory[address + 20'd1] <= data_out[15:8];
                    $display("W %05h %02h", address + 20'd1, data_out[15:8]);
                end
            end

            if (retire)
            begin
                if (dut.x_op == dut.OP_STORE && dut.fetch_full && !dut.issue)
                    $fatal(1, "Data store discarded a prefetched instruction");
                if (pc !== previous_pc) $fatal(1, "Retirement PC is discontinuous");
                previous_pc = next_pc;
                // Sample after the writes on the retirement edge.
                fork
                    begin : trace_retire
                        reg [31:0] old_pc, new_pc;
                        old_pc = pc;
                        new_pc = next_pc;
                        #1;
                        trace_state("R", old_pc, new_pc);
                    end
                join
                retired = retired + 1;
                if (retired == steps) $finish;
            end
            else if (fault)
            begin
                if (valid) $fatal(1, "Fault must quiesce the bus");
                trace_state("F", pc, previous_pc);
                $finish;
            end
        end
endmodule
