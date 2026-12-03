`timescale 1ns/1ps

// Gate-level functional testbench for the synthesized morph_top netlist.
// It uses only the SPI interface, so it can be compiled against
// syn/morph_top_native.v + the CP8D behavioral cell models. The RTL-only
// hierarchical probes in tb_morph_stress.v are intentionally omitted.

module tb_morph_gate;
    reg SCLK;
    reg CS_N;
    reg MOSI;
    wire MISO;
    reg RESET_N;

    integer errors;
    integer test_count;
    integer edge_count;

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

    // Write with an arbitrary opcode, used to prove invalid opcodes are ignored.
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

    // Send only seven of the eight data bits. The receiver must not commit an
    // incomplete write when CS_N returns high and resets the SPI parser.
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
            if (status !== 8'h00 || result_value !== 32'h00000000) begin
                $display("FAIL: CLEAR status/result wrong (status=0x%02x acc=0x%08x)",
                         status, result_value);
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
                $display("FAIL: test %0d STATUS expected 0x02, got 0x%02x",
                         test_count, status);
                errors = errors + 1;
            end
            if (actual !== expected) begin
                $display("FAIL: test %0d expected ACC=0x%08x, got 0x%08x",
                         test_count, expected, actual);
                errors = errors + 1;
            end else begin
                $display("PASS: gate arithmetic test %0d ACC=0x%08x",
                         test_count, actual);
            end
        end
    endtask

    reg [7:0] status;
    reg [31:0] result_value;

    initial begin
`ifdef SDF_ANNOTATE
        $sdf_annotate(`SDF_FILE, dut);
`endif
        SCLK = 1'b0;
        CS_N = 1'b1;
        MOSI = 1'b0;
        RESET_N = 1'b0;
        errors = 0;
        test_count = 0;
        edge_count = 0;

        #20 RESET_N = 1'b1;
        #10;

        clear_accumulator;
        run_and_check(8'h80, 8'hF8, 8'h80, 8'hF8, 32'h00000800);
        clear_accumulator;
        run_and_check(8'h7F, 8'hF8, 8'h7F, 8'hF8, 32'hFFFFF810);
        clear_accumulator;
        run_and_check(8'h80, 8'h07, 8'h7F, 8'hF8, 32'hFFFFF888);
        clear_accumulator;
        run_and_check(8'h7F, 8'h07, 8'h7F, 8'h07, 32'h000006F2);
        clear_accumulator;
        run_and_check(8'h02, 8'hF3, 8'h03, 8'hA7, 32'h0000001B);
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

        // --- SPI / pipeline edge cases (public interface only) ---------------
        // Invalid register read returns zero.
        spi_read(8'h7F, status);
        edge_count = edge_count + 1;
        if (status !== 8'h00) begin
            $display("FAIL: gate edge %0d invalid register read expected 0, got 0x%02x",
                     edge_count, status);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d invalid register read returns zero", edge_count);
        end

        // Accumulator must be retained across two START commands.
        clear_accumulator;
        load_operands(8'h01, 8'h01, 8'h01, 8'h01);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        load_operands(8'h03, 8'h04, 8'h05, 8'h02);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        edge_count = edge_count + 1;
        if (status !== 8'h02 || result_value !== 32'd24) begin
            $display("FAIL: gate edge %0d retention expected 24/status 0x02, got %0d/0x%02x",
                     edge_count, result_value, status);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d accumulator retained across START", edge_count);
        end

        // Wrong CONTROL data must not launch a MAC operation.
        clear_accumulator;
        load_operands(8'h03, 8'h04, 8'h05, 8'h02);
        spi_write(8'h00, 8'h00);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        edge_count = edge_count + 1;
        if (status !== 8'h00 || result_value !== 32'h00000000) begin
            $display("FAIL: gate edge %0d invalid CONTROL launched MAC", edge_count);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d invalid CONTROL value ignored", edge_count);
        end

        // Invalid opcode must not modify operand registers.
        clear_accumulator;
        load_operands(8'h01, 8'h01, 8'h01, 8'h01);
        spi_write_with_opcode(8'h99, 8'h10, 8'h7F);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        edge_count = edge_count + 1;
        if (status !== 8'h02 || result_value !== 32'd2) begin
            $display("FAIL: gate edge %0d invalid opcode expected 2, got %0d",
                     edge_count, result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d invalid opcode ignored", edge_count);
        end

        // Incomplete seven-bit data write must not commit A0.
        clear_accumulator;
        load_operands(8'h01, 8'h01, 8'h01, 8'h01);
        spi_write_partial_data(8'h10, 8'h7F);
        spi_write(8'h00, 8'h01);
        spi_read(8'h01, status);
        read_accumulator(result_value);
        edge_count = edge_count + 1;
        if (status !== 8'h02 || result_value !== 32'd2) begin
            $display("FAIL: gate edge %0d partial write expected 2, got %0d",
                     edge_count, result_value);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d incomplete SPI write discarded", edge_count);
        end

        // Hardware reset during an in-flight MAC must abort and clear it.
        clear_accumulator;
        load_operands(8'h01, 8'h01, 8'h01, 8'h01);
        spi_write(8'h00, 8'h01);
        RESET_N = 1'b0;
        #10;
        RESET_N = 1'b1;
        #10;
        spi_read(8'h01, status);
        read_accumulator(result_value);
        edge_count = edge_count + 1;
        if (status !== 8'h00 || result_value !== 32'h00000000) begin
            $display("FAIL: gate edge %0d reset failed to abort MAC", edge_count);
            errors = errors + 1;
        end else begin
            $display("PASS: gate edge %0d reset aborts in-flight MAC", edge_count);
        end

        if (errors == 0) begin
            $display("PASS: MORPH gate-level test (%0d arithmetic vectors, %0d edge cases)",
                     test_count, edge_count);
        end else begin
            $display("FAIL: MORPH gate-level test had %0d errors", errors);
        end
        $finish;
    end
endmodule
