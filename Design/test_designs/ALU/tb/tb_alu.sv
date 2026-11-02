`timescale 1ns/1ps
module tb_alu;
    import alu_pkg::*;
    parameter integer WIDTH = 32;
    localparam integer TAG_WIDTH = 8;
    logic clk = 0;
    always #5 clk = ~clk;
    logic rst_n = 0, flush = 0, req_valid = 0, req_ready;
    logic [4:0] opcode = 0;
    logic [WIDTH-1:0] a = 0, b = 0, result;
    logic [TAG_WIDTH-1:0] tag = 0, response_tag;
    logic resp_valid, resp_ready = 0, illegal, busy;
    logic [3:0] flags;
    integer tests = 0, cancellation_tests = 0, cycles = 0, trace_fd;
    integer latency, i, j;
    logic [31:0] rng = 32'h6d2b79f5;
    logic [WIDTH-1:0] random_a, random_b;
    logic [4:0] random_op;
    logic [WIDTH-1:0] minimum, maximum;
    string trace_path, vcd_path;
    reg accepted_at_edge, retired_at_edge;

    alu_top #(.WIDTH(WIDTH), .TAG_WIDTH(TAG_WIDTH)) dut (
        .clk_i(clk), .rst_ni(rst_n), .flush_i(flush), .req_valid_i(req_valid),
        .req_ready_o(req_ready), .req_opcode_i(opcode), .req_a_i(a), .req_b_i(b), .req_tag_i(tag),
        .resp_valid_o(resp_valid), .resp_ready_i(resp_ready), .resp_result_o(result),
        .resp_flags_o(flags), .resp_tag_o(response_tag), .resp_illegal_o(illegal), .busy_o(busy));

    function automatic logic [31:0] next_random(input logic [31:0] value);
        logic [31:0] x;
        begin
            x = value ^ (value << 13);
            x = x ^ (x >> 17);
            next_random = x ^ (x << 5);
        end
    endfunction

    task automatic random_operand(output logic [WIDTH-1:0] value);
        integer bit_index;
        begin
            value = '0;
            for (bit_index = 0; bit_index < WIDTH; bit_index = bit_index + 1) begin
                rng = next_random(rng);
                value[bit_index] = rng[0];
            end
        end
    endtask

    task automatic reference_model(
        input logic [4:0] op,
        input logic [WIDTH-1:0] aa, bb,
        output logic [WIDTH-1:0] expected,
        output logic [3:0] expected_flags,
        output logic expected_illegal
    );
        logic [WIDTH:0] wide;
        logic signed [2*WIDTH-1:0] signed_product;
        logic [2*WIDTH-1:0] unsigned_product;
        integer shift_amount;
        begin
            expected = '0;
            expected_flags = '0;
            expected_illegal = 0;
            shift_amount = integer'(bb) & (WIDTH - 1);
            signed_product = $signed(aa) * $signed(bb);
            unsigned_product = aa * bb;
            case (op)
                OP_ADD: begin
                    wide = {1'b0, aa} + {1'b0, bb};
                    expected = wide[WIDTH-1:0];
                    expected_flags[FLAG_C] = wide[WIDTH];
                    expected_flags[FLAG_V] = (aa[WIDTH-1] == bb[WIDTH-1]) &&
                                             (expected[WIDTH-1] != aa[WIDTH-1]);
                end
                OP_SUB: begin
                    expected = aa - bb;
                    expected_flags[FLAG_C] = (aa >= bb);
                    expected_flags[FLAG_V] = (aa[WIDTH-1] != bb[WIDTH-1]) &&
                                             (expected[WIDTH-1] != aa[WIDTH-1]);
                end
                OP_AND: expected = aa & bb;
                OP_OR: expected = aa | bb;
                OP_XOR: expected = aa ^ bb;
                OP_NOT: expected = ~aa;
                OP_SLL: expected = aa << shift_amount;
                OP_SRL: expected = aa >> shift_amount;
                OP_SRA: expected = $signed(aa) >>> shift_amount;
                OP_ROL: expected = (aa << shift_amount) | (aa >> ((WIDTH - shift_amount) % WIDTH));
                OP_ROR: expected = (aa >> shift_amount) | (aa << ((WIDTH - shift_amount) % WIDTH));
                OP_SLT: expected = {{(WIDTH-1){1'b0}}, ($signed(aa) < $signed(bb))};
                OP_SLTU: expected = {{(WIDTH-1){1'b0}}, (aa < bb)};
                OP_MIN: expected = ($signed(aa) < $signed(bb)) ? aa : bb;
                OP_MAX: expected = ($signed(aa) > $signed(bb)) ? aa : bb;
                OP_MUL: expected = unsigned_product[WIDTH-1:0];
                OP_MULH: expected = signed_product[2*WIDTH-1:WIDTH];
                OP_MULHU: expected = unsigned_product[2*WIDTH-1:WIDTH];
                OP_PASSB: expected = bb;
                default: expected_illegal = 1;
            endcase
            expected_flags[FLAG_N] = expected[WIDTH-1];
            expected_flags[FLAG_Z] = (expected == '0);
        end
    endtask

    task automatic transact(input logic [4:0] op, input logic [WIDTH-1:0] aa, bb,
                            input integer stall_cycles, input logic inject_busy_request);
        logic [WIDTH-1:0] expected;
        logic [3:0] expected_flags;
        logic expected_illegal;
        logic [TAG_WIDTH-1:0] expected_tag;
        integer elapsed, required_latency, k;
        begin
            reference_model(op, aa, bb, expected, expected_flags, expected_illegal);
            expected_tag = TAG_WIDTH'(tests + 1);
            @(negedge clk);
            if (req_ready !== 1'b1) $fatal(1, "Not ready before transaction");
            req_valid = 1; opcode = op; a = aa; b = bb; tag = expected_tag;
            @(posedge clk); #1;
            if (req_ready !== 0 || busy !== 1) $fatal(1, "Request was not captured");
            @(negedge clk);
            req_valid = inject_busy_request;
            // Change inputs to prove that the transaction uses captured operands/tag.
            opcode = OP_XOR; a = ~aa; b = ~bb; tag = ~expected_tag;
            elapsed = 0;
            while (resp_valid !== 1'b1) begin
                @(posedge clk); #1;
                elapsed = elapsed + 1;
                if (req_ready !== 0) $fatal(1, "Accepted a second outstanding request");
                if (elapsed > WIDTH + 4) $fatal(1, "Response timeout");
            end
            required_latency = (op == OP_MUL || op == OP_MULH || op == OP_MULHU) ? WIDTH + 2 : 1;
            if (elapsed != required_latency)
                $fatal(1, "Latency mismatch op=%0d got=%0d expected=%0d", op, elapsed, required_latency);
            for (k = 0; k <= stall_cycles; k = k + 1) begin
                if ({result, flags, response_tag, illegal} !== {expected, expected_flags, expected_tag, expected_illegal})
                    $fatal(1, "Mismatch W=%0d op=%0d a=%h b=%h result=%h expected=%h flags=%h expected_flags=%h", WIDTH, op, aa, bb, result, expected, flags, expected_flags);
                if (resp_valid !== 1 || req_ready !== 0 || busy !== 1)
                    $fatal(1, "Handshake instability during backpressure");
                if (k < stall_cycles) begin @(posedge clk); #1; end
            end
            @(negedge clk); req_valid = 0; resp_ready = 1;
            @(posedge clk); #1;
            if (resp_valid !== 0 || busy !== 0 || req_ready !== 1)
                $fatal(1, "Response did not retire cleanly");
            @(negedge clk); resp_ready = 0;
            tests = tests + 1;
        end
    endtask

    // phase 0 cancels in EXEC, phase 1 cancels MUL_WAIT, phase 2 cancels RESP.
    task automatic cancel_transaction(input integer phase, input logic use_reset);
        integer wait_cycles;
        begin
            @(negedge clk);
            req_valid = 1; opcode = (phase == 2) ? OP_ADD : OP_MULH;
            a = WIDTH'(-3); b = WIDTH'(7); tag = 8'hde;
            @(posedge clk); #1;
            @(negedge clk); req_valid = 0;
            if (phase == 1) begin repeat (3) @(negedge clk); end
            if (phase == 2) begin
                wait_cycles = 0;
                while (!resp_valid) begin
                    @(negedge clk); wait_cycles = wait_cycles + 1;
                    if (wait_cycles > WIDTH + 4) $fatal(1, "Cancel setup timeout");
                end
            end
            if (use_reset) rst_n = 0; else flush = 1;
            #1;
            if (req_ready !== 0 || resp_valid !== 0) $fatal(1, "Cancel must mask transfers");
            @(posedge clk); #1;
            if (busy !== 0 || dut.u_multiplier.busy_o !== 0)
                $fatal(1, "Cancel did not clear controller and multiplier");
            @(negedge clk); rst_n = 1; flush = 0;
            repeat (WIDTH + 4) begin
                @(posedge clk); #1;
                if (resp_valid !== 0) $fatal(1, "Ghost response after cancellation");
            end
            cancellation_tests = cancellation_tests + 1;
        end
    endtask

    always @(posedge clk) begin
        accepted_at_edge = req_valid && req_ready;
        retired_at_edge = resp_valid && resp_ready;
        #1;
        cycles = cycles + 1;
        if (trace_fd != 0)
            $fwrite(trace_fd, "%0t,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%h,%h,%h,%h,%0d,%0d,%0d\n",
                    $time, rst_n, flush, dut.state_q, req_valid, req_ready, resp_valid,
                    resp_ready, accepted_at_edge, retired_at_edge, a, b, result, flags,
                    response_tag, illegal, busy);
    end

    initial begin
        trace_fd = 0;
        if ($value$plusargs("TRACE=%s", trace_path)) begin
            trace_fd = $fopen(trace_path, "w");
            if (trace_fd == 0) $fatal(1, "Cannot open trace CSV");
            $fwrite(trace_fd, "time_ps,rst_n,flush,state,req_valid,req_ready,resp_valid,resp_ready,accepted,retired,a,b,result,flags,tag,illegal,busy\n");
        end
        if ($value$plusargs("VCD=%s", vcd_path)) begin $dumpfile(vcd_path); $dumpvars(0, tb_alu); end
        minimum = {1'b1, {(WIDTH-1){1'b0}}};
        maximum = {1'b0, {(WIDTH-1){1'b1}}};
        repeat (3) @(negedge clk);
        rst_n = 1;
        if ($test$plusargs("DEMO")) begin
            transact(OP_ADD, WIDTH'(7), WIDTH'(5), 3, 0);
            transact(OP_MULH, WIDTH'(-3), WIDTH'(7), 0, 1);
            cancel_transaction(1, 0);
            transact(OP_SUB, WIDTH'(0), WIDTH'(1), 1, 0);
        end else begin
            // Directed corner vectors for all legal and reserved opcodes.
            for (i = 0; i < 32; i = i + 1) begin
                transact(5'(i), '0, '0, i % 3, 0);
                transact(5'(i), '1, WIDTH'(1), i % 4, 0);
                transact(5'(i), minimum, '1, 0, 0);
                transact(5'(i), maximum, WIDTH'(1), 0, 0);
                transact(5'(i), minimum, minimum, 1, 0);
                transact(5'(i), maximum, WIDTH'(WIDTH - 1), 0, 0);
                transact(5'(i), minimum | WIDTH'(1), WIDTH'(WIDTH), 0, 0);
            end
            // Reproducible randomized operands, opcodes, stalls and busy requests.
            for (j = 0; j < 300; j = j + 1) begin
                random_operand(random_a); random_operand(random_b);
                rng = next_random(rng); random_op = rng[4:0];
                transact(random_op, random_a, random_b, integer'(rng[7:5]), rng[8]);
            end
            for (i = 0; i < 3; i = i + 1) begin
                cancel_transaction(i, 0);
                transact(OP_ADD, WIDTH'(13), WIDTH'(29), 0, 0);
                cancel_transaction(i, 1);
                transact(OP_XOR, WIDTH'(13), WIDTH'(29), 0, 0);
            end
        end
        repeat (3) @(negedge clk);
        if (trace_fd != 0) $fclose(trace_fd);
        $display("PASS WIDTH=%0d transactions=%0d cancellation_tests=%0d cycles=%0d", WIDTH, tests, cancellation_tests, cycles);
        $finish;
    end
    initial begin #2000000; $fatal(1, "Global watchdog expired"); end
endmodule
