`timescale 1ns/1ps

// MORPH extended RTL verification testbench (Verilog-2001).
// Uses the public SPI interface for transactions and limited hierarchical
// checks for internal pipeline-state timing that cannot be observed through
// the short one-operation SPI protocol alone.

module tb_morph_stress;
    reg SCLK;
    reg CS_N;
    reg MOSI;
    wire MISO;
    reg RESET_N;

    integer errors;
    integer test_count;
    integer i;

    morph_top dut (
        .SCLK(SCLK),
        .CS_N(CS_N),
        .MOSI(MOSI),
        .MISO(MISO),
        .RESET_N(RESET_N)
    );

    task spi_transfer_byte;
        input [7:0] tx;
        output [7:0] rx;
        integer bit_index;
        begin
            rx = 8'h00;
            for (bit_index = 7; bit_index >= 0; bit_index = bit_index - 1) begin
                MOSI = tx[bit_index];
                #5 SCLK = 1'b1;
                #1 rx[bit_index] = MISO;
                #4 SCLK = 1'b0;
                #5;
            end
        end
    endtask

    task spi_write;
        input [7:0] reg_address;
        input [7:0] value;
        reg [7:0] unused;
        begin
            CS_N = 1'b0;
            #2;
            spi_transfer_byte(8'h02, unused);
            spi_transfer_byte(reg_address, unused);
            spi_transfer_byte(value, unused);
            CS_N = 1'b1;
            #2;
        end
    endtask

    task spi_read;
        input [7:0] reg_address;
        output [7:0] value;
        reg [7:0] unused;
        begin
            CS_N = 1'b0;
            #2;
            spi_transfer_byte(8'h03, unused);
            spi_transfer_byte(reg_address, unused);
            spi_transfer_byte(8'h00, value);
            CS_N = 1'b1;
            #2;
        end
    endtask

    task spi_write_with_opcode;
        input [7:0] opcode;
        input [7:0] reg_address;
        input [7:0] value;
        reg [7:0] unused;
        begin
            CS_N = 1'b0;
            #2;
            spi_transfer_byte(opcode, unused);
            spi_transfer_byte(reg_address, unused);
            spi_transfer_byte(value, unused);
            CS_N = 1'b1;
            #2;
        end
    endtask

    // Send only seven of the eight data bits. The receiver must not commit
    // an incomplete write when CS_N returns high.
    task spi_write_partial_data;
        input [7:0] reg_address;
        input [7:0] value;
        integer bit_index;
        reg [7:0] unused;
        begin
            CS_N = 1'b0;
            #2;
            spi_transfer_byte(8'h02, unused);
            spi_transfer_byte(reg_address, unused);
            for (bit_index = 7; bit_index >= 1; bit_index = bit_index - 1) begin
                MOSI = value[bit_index];
                #5 SCLK = 1'b1;
                #5 SCLK = 1'b0;
                #5;
            end
            CS_N = 1'b1;
            #2;
        end
    endtask

    task clock_one_edge_with_cs_high;
        begin
            CS_N = 1'b1;
            MOSI = 1'b0;
            #5 SCLK = 1'b1;
            #5 SCLK = 1'b0;
            #5;
        end
    endtask

    task read_accumulator;
        output [31:0] value;
        reg [7:0] b0, b1, b2, b3;
        begin
            spi_read(8'h20, b0);
            spi_read(8'h21, b1);
            spi_read(8'h22, b2);
            spi_read(8'h23, b3);
            value = {b0, b1, b2, b3};
        end
    endtask

    task clear_accumulator;
        reg [7:0] status;
        reg [31:0] result_value;
        begin
            spi_write(8'h00, 8'h02);
            spi_read(8'h01, status);
            read_accumulator(result_value);
            if (status !== 8'h00) begin
                $display("FAIL: CLEAR status expected 0x00, got 0x%02x", status);
                errors = errors + 1;
            end
            if (result_value !== 32'h00000000) begin
                $display("FAIL: CLEAR result expected 0, got 0x%08x", result_value);
                errors = errors + 1;
            end
        end
    endtask

    task load_operands;
        input [7:0] aa0;
        input [7:0] ww0;
        input [7:0] aa1;
        input [7:0] ww1;
        begin
            spi_write(8'h10, aa0);
            spi_write(8'h11, ww0);
            spi_write(8'h12, aa1);
            spi_write(8'h13, ww1);
        end
    endtask

    task run_and_check;
        input [7:0] aa0;
        input [7:0] ww0;
        input [7:0] aa1;
        input [7:0] ww1;
        input [31:0] expected;
        reg [7:0] status;
        reg [31:0] actual;
        begin
            load_operands(aa0, ww0, aa1, ww1);
            spi_write(8'h00, 8'h01);
            spi_read(8'h01, status);
            read_accumulator(actual);
            test_count = test_count + 1;
            if (status !== 8'h02) begin
                $display("FAIL: test %0d STATUS expected 0x02, got 0x%02x", test_count, status);
                errors = errors + 1;
            end
            if (actual !== expected) begin
                $display("FAIL: test %0d expected ACC=0x%08x, got 0x%08x", test_count, expected, actual);
                errors = errors + 1;
            end else begin
                $display("PASS: arithmetic test %0d ACC=0x%08x", test_count, actual);
            end
        end
    endtask

    reg [7:0] status;
    reg [31:0] result_value;

    initial begin
        SCLK = 1'b0;
        CS_N = 1'b1;
        MOSI = 1'b0;
        RESET_N = 1'b0;
        errors = 0;
        test_count = 0;

        #20 RESET_N = 1'b1;
        #10;

        // Reset state.
        if (dut.accumulator_reg !== 32'h00000000 || dut.done_reg !== 1'b0 || dut.mac_state !== 2'd0) begin
            $display("FAIL: reset values are incorrect");
            errors = errors + 1;
        end

        // Signed arithmetic boundaries: (-128)*(-8) twice = +2048.
        clear_accumulator;
        run_and_check(8'h80, 8'hF8, 8'h80, 8'hF8, 32'h00000800);

        // Positive maximum activation times minimum signed weight: -2032.
        clear_accumulator;
        run_and_check(8'h7F, 8'hF8, 8'h7F, 8'hF8, 32'hFFFFF810);

        // Mixed negative products: (-128*7) + (127*-8) = -1912.
        clear_accumulator;
        run_and_check(8'h80, 8'h07, 8'h7F, 8'hF8, 32'hFFFFF888);

        // Positive boundary using maximum positive activation and weight.
        clear_accumulator;
        run_and_check(8'h7F, 8'h07, 8'h7F, 8'h07, 32'h000006F2);

        // Upper weight nibble is ignored; low nibble 0x7 is +7.
        clear_accumulator;
        run_and_check(8'h02, 8'hF3, 8'h03, 8'hA7, 32'h0000001B);

        // Mixed signs: (-1 * -1) + (-2 * 3) = -5.
        clear_accumulator;
        run_and_check(8'hFF, 8'hFF, 8'hFE, 8'h03, 32'hFFFFFFFB);

        // Additional arithmetic edge cases: zeros, cancellation, signed weight
        // limits, ignored upper weight nibble and alternating-sign patterns.
        clear_accumulator;
        run_and_check(8'h00, 8'h00, 8'h00, 8'h00, 32'h00000000);
        clear_accumulator;
        run_and_check(8'h7F, 8'h07, 8'h5A, 8'h00, 32'h00000379);
        clear_accumulator;
        run_and_check(8'h7F, 8'h07, 8'h81, 8'h07, 32'h00000000);
        clear_accumulator;
        run_and_check(8'h01, 8'h08, 8'h01, 8'h07, 32'hFFFFFFFF);
        clear_accumulator;
        run_and_check(8'hFF, 8'h0F, 8'h01, 8'hF7, 32'h00000008);
        clear_accumulator;
        run_and_check(8'h80, 8'hF8, 8'h7F, 8'h01, 32'h0000047F);
        clear_accumulator;
        run_and_check(8'h55, 8'h07, 8'hAA, 8'h07, 32'hFFFFFFF9);
        clear_accumulator;
        run_and_check(8'h80, 8'hF8, 8'h7F, 8'hF8, 32'h00000008);

        // Accumulator retention across two START commands: 5 + 22 = 27.
        clear_accumulator;
        load_operands(8'h01, 8'h01, 8'h02, 8'h02);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        load_operands(8'h03, 8'h04, 8'h05, 8'h02);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        if (result_value !== 32'd27) begin
            $display("FAIL: repeated accumulation expected 27, got %0d", result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: repeated accumulation result=27");
        end

        // Invalid address write must not modify operand registers.
        spi_write(8'h14, 8'h7F);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        if (result_value !== 32'd49) begin
            // Existing operands produce 3*4 + 5*2 = 22; 27 + 22 = 49.
            $display("FAIL: invalid address write changed behaviour; expected 49, got %0d", result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: invalid register address ignored");
        end

        // Invalid opcode must not alter A0. The next valid START adds 22.
        spi_write_with_opcode(8'h99, 8'h10, 8'h64);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        if (result_value !== 32'd71) begin
            $display("FAIL: invalid opcode changed behaviour; expected 71, got %0d", result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: invalid opcode ignored");
        end

        // Incomplete seven-bit data write must not commit A0.
        spi_write_partial_data(8'h10, 8'h7F);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        if (result_value !== 32'd93) begin
            $display("FAIL: incomplete write affected A0; expected 93, got %0d", result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: incomplete SPI write discarded");
        end

        // Wrong CONTROL data must not start a MAC operation.
        clear_accumulator;
        load_operands(8'h03, 8'h04, 8'h05, 8'h02);
        spi_write(8'h00, 8'h00);
        if (dut.mac_state !== 2'd0 || dut.accumulator_reg !== 32'h00000000) begin
            $display("FAIL: invalid START value triggered operation");
            errors = errors + 1;
        end else begin
            $display("PASS: invalid CONTROL value ignored");
        end

        // Shared-clock pause/resume: after START, SCLK stops and MAC must hold.
        spi_write(8'h00, 8'h01);
        if (dut.mac_state !== 2'd1 || dut.busy !== 1'b1) begin
            $display("FAIL: MAC did not enter STAGE_1 after START");
            errors = errors + 1;
        end
        #100;
        if (dut.mac_state !== 2'd1 || dut.accumulator_reg !== 32'h00000000) begin
            $display("FAIL: MAC progressed without SCLK edges");
            errors = errors + 1;
        end else begin
            $display("PASS: MAC pauses when shared SCLK stops");
        end
        clock_one_edge_with_cs_high;
        if (dut.mac_state !== 2'd2 || dut.partial_sum_reg !== 13'sd22) begin
            $display("FAIL: Stage 1 did not capture partial sum 22");
            errors = errors + 1;
        end
        #100;
        if (dut.mac_state !== 2'd2) begin
            $display("FAIL: MAC left STAGE_2 without another SCLK edge");
            errors = errors + 1;
        end
        clock_one_edge_with_cs_high;
        if (dut.mac_state !== 2'd0 || dut.accumulator_reg !== 32'd22 || dut.done_reg !== 1'b1) begin
            $display("FAIL: Stage 2 did not commit accumulator correctly");
            errors = errors + 1;
        end else begin
            $display("PASS: two pipeline stages advance on two SCLK edges");
        end

        // Hardware reset during a new in-flight operation aborts and clears it.
        load_operands(8'h01, 8'h01, 8'h01, 8'h01);
        spi_write(8'h00, 8'h01);
        if (dut.mac_state !== 2'd1) begin
            $display("FAIL: expected STAGE_1 before reset-abort test");
            errors = errors + 1;
        end
        RESET_N = 1'b0;
        #10;
        if (dut.mac_state !== 2'd0 || dut.accumulator_reg !== 32'h00000000 || dut.done_reg !== 1'b0) begin
            $display("FAIL: asynchronous reset did not abort and clear MAC");
            errors = errors + 1;
        end else begin
            $display("PASS: reset aborts an in-flight operation and clears state");
        end
        RESET_N = 1'b1;
        #10;

        // Invalid reads return zero.
        spi_read(8'h7F, status);
        if (status !== 8'h00) begin
            $display("FAIL: invalid register read expected 0, got 0x%02x", status);
            errors = errors + 1;
        end else begin
            $display("PASS: invalid register read returns zero");
        end

        if (errors == 0) begin
            $display("PASS: MORPH extended stress test (%0d arithmetic vectors + SPI/pipeline edge cases)",
                     test_count);
        end else begin
            $display("FAIL: MORPH extended stress test had %0d errors", errors);
        end
        $finish;
    end
endmodule
