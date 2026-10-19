// =============================================================
// Module      : adder4bit_tb
// Description : Self-checking testbench for adder4bit.
//               - Dumps waveforms to adder4bit.vcd
//               - Runs a directed set of vectors + an exhaustive
//                 sweep of all 256 (a,b) combinations for cin=0/1
//               - Reports PASS/FAIL for each vector
// =============================================================

`timescale 1ns/1ps

module adder4bit_tb;

    logic [3:0] a, b;
    logic       cin;
    logic [3:0] sum;
    logic       cout;

    integer errors = 0;
    integer checks = 0;

    // Device under test
    adder4bit dut (
        .a    (a),
        .b    (b),
        .cin  (cin),
        .sum  (sum),
        .cout (cout)
    );

    // Reference model + checker
    task automatic check_vector(input [3:0] ta, input [3:0] tb, input tc);
        logic [4:0] expected;
        begin
            a = ta; b = tb; cin = tc;
            #5; // allow combinational logic to settle

            expected = ta + tb + tc;
            checks   = checks + 1;

            if ({cout, sum} !== expected) begin
                errors = errors + 1;
                $display("FAIL: a=%0d b=%0d cin=%0d | got sum=%0d cout=%0d | exp sum=%0d cout=%0d",
                          ta, tb, tc, sum, cout, expected[3:0], expected[4]);
            end else begin
                $display("PASS: a=%0d b=%0d cin=%0d | sum=%0d cout=%0d",
                          ta, tb, tc, sum, cout);
            end
            #5;
        end
    endtask

    initial begin
        // Waveform dump
        $dumpfile("adder4bit.vcd");
        $dumpvars(0, adder4bit_tb);

        // Directed test vectors
        check_vector(4'd0,  4'd0,  1'b0); // 0 + 0
        check_vector(4'd1,  4'd1,  1'b0); // simple add, no carry
        check_vector(4'd15, 4'd1,  1'b0); // overflow into cout
        check_vector(4'd15, 4'd15, 1'b1); // max + max + cin
        check_vector(4'd7,  4'd8,  1'b0); // 7 + 8 = 15 (no carry out)
        check_vector(4'd5,  4'd3,  1'b1); // cin propagation
        check_vector(4'd0,  4'd0,  1'b1); // only cin set

        // Exhaustive sweep of all input combinations
        for (int ta = 0; ta < 16; ta++) begin
            for (int tb = 0; tb < 16; tb++) begin
                check_vector(ta[3:0], tb[3:0], 1'b0);
                check_vector(ta[3:0], tb[3:0], 1'b1);
            end
        end

        $display("--------------------------------------------------");
        $display("TOTAL CHECKS = %0d, ERRORS = %0d", checks, errors);
        if (errors == 0)
            $display("RESULT: ALL TESTS PASSED");
        else
            $display("RESULT: %0d TEST(S) FAILED", errors);
        $display("--------------------------------------------------");

        $finish;
    end

endmodule
