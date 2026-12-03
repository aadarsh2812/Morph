// MORPH - two-lane, two-stage pipelined MAC with shared SPI/MAC clock
// First RTL baseline: register-based SPI, one register byte per transaction.
// SCLK clocks both the SPI parser and MAC pipeline. CS_N does not gate SCLK.

module morph_rca #(
    parameter integer WIDTH = 13
) (
    input  wire [WIDTH-1:0] a,
    input  wire [WIDTH-1:0] b,
    output wire [WIDTH-1:0] sum
);
    wire [WIDTH:0] carry;
    assign carry[0] = 1'b0;

    genvar i;
    generate
        for (i = 0; i < WIDTH; i = i + 1) begin : gen_rca
            assign sum[i] = a[i] ^ b[i] ^ carry[i];
            assign carry[i+1] = (a[i] & b[i]) |
                                (a[i] & carry[i]) |
                                (b[i] & carry[i]);
        end
    endgenerate
endmodule

module morph_top (
    input  wire SCLK,
    input  wire CS_N,
    input  wire MOSI,
    output reg  MISO,
    input  wire RESET_N
);
    // SPI commands and register addresses
    localparam [7:0] OP_WRITE = 8'h02;
    localparam [7:0] OP_READ  = 8'h03;

    localparam [7:0] ADDR_CONTROL = 8'h00;
    localparam [7:0] ADDR_STATUS  = 8'h01;
    localparam [7:0] ADDR_A0      = 8'h10;
    localparam [7:0] ADDR_W0      = 8'h11;
    localparam [7:0] ADDR_A1      = 8'h12;
    localparam [7:0] ADDR_W1      = 8'h13;
    localparam [7:0] ADDR_RESULT0 = 8'h20; // ACC[31:24]
    localparam [7:0] ADDR_RESULT1 = 8'h21; // ACC[23:16]
    localparam [7:0] ADDR_RESULT2 = 8'h22; // ACC[15:8]
    localparam [7:0] ADDR_RESULT3 = 8'h23; // ACC[7:0]

    localparam [1:0] PH_OPCODE  = 2'd0;
    localparam [1:0] PH_ADDRESS = 2'd1;
    localparam [1:0] PH_DATA    = 2'd2;
    localparam [1:0] PH_IGNORE  = 2'd3;

    localparam [1:0] MAC_IDLE   = 2'd0;
    localparam [1:0] MAC_STAGE1 = 2'd1;
    localparam [1:0] MAC_STAGE2 = 2'd2;

    // CS_N asynchronously resets only the SPI-side logic. Combining CS_N and
    // RESET_N creates one active-low asynchronous reset for those registers.
    wire spi_reset_n = RESET_N & ~CS_N;

    // SPI receive/parser registers.
    reg [1:0] spi_phase;
    reg [2:0] bit_count;
    reg [7:0] rx_shift;
    reg [7:0] opcode;
    reg [7:0] address;
    reg       read_active;

    wire [7:0] rx_byte_next = {rx_shift[6:0], MOSI};
    wire       byte_done = (bit_count == 3'd7);
    wire       write_data_commit = !CS_N && byte_done &&
                                   (spi_phase == PH_DATA) &&
                                   (opcode == OP_WRITE);
    wire       start_commit = write_data_commit &&
                              (address == ADDR_CONTROL) &&
                              (rx_byte_next == 8'h01);
    wire       clear_commit = write_data_commit &&
                              (address == ADDR_CONTROL) &&
                              (rx_byte_next == 8'h02);

    // MAC operand and result registers
    reg signed [7:0] a0_reg;
    reg signed [7:0] a1_reg;
    reg signed [3:0] w0_reg;
    reg signed [3:0] w1_reg;
    reg signed [12:0] partial_sum_reg;
    reg signed [31:0] accumulator_reg;
    reg [1:0] mac_state;
    reg done_reg;

    wire busy = (mac_state != MAC_IDLE);
    wire done = done_reg;

    // Explicitly extend operands before multiplication so the 12-bit result
    // width is unambiguous for signed 8-bit by signed 4-bit multiplication.
    wire signed [11:0] a0_ext = {{4{a0_reg[7]}}, a0_reg};
    wire signed [11:0] a1_ext = {{4{a1_reg[7]}}, a1_reg};
    wire signed [11:0] w0_ext = {{8{w0_reg[3]}}, w0_reg};
    wire signed [11:0] w1_ext = {{8{w1_reg[3]}}, w1_reg};
    wire signed [11:0] product0 = a0_ext * w0_ext;
    wire signed [11:0] product1 = a1_ext * w1_ext;

    wire [12:0] product0_13 = {product0[11], product0};
    wire [12:0] product1_13 = {product1[11], product1};
    wire [12:0] partial_sum_comb;

    morph_rca #(.WIDTH(13)) u_stage1_rca (
        .a(product0_13),
        .b(product1_13),
        .sum(partial_sum_comb)
    );

    wire [31:0] partial_sum_ext = {{19{partial_sum_reg[12]}}, partial_sum_reg};
    wire [31:0] accumulator_sum;

    morph_rca #(.WIDTH(32)) u_stage2_rca (
        .a(accumulator_reg),
        .b(partial_sum_ext),
        .sum(accumulator_sum)
    );

    // Read data is captured when the address byte completes. Result bytes
    // are read independently; there is no burst or auto-increment support.
    function [7:0] read_register;
        input [7:0] reg_address;
        begin
            case (reg_address)
                ADDR_STATUS:  read_register = {6'b0, done, busy};
                ADDR_RESULT0: read_register = accumulator_reg[31:24];
                ADDR_RESULT1: read_register = accumulator_reg[23:16];
                ADDR_RESULT2: read_register = accumulator_reg[15:8];
                ADDR_RESULT3: read_register = accumulator_reg[7:0];
                default:      read_register = 8'h00;
            endcase
        end
    endfunction

    // SPI command/address/data parser and operand register writes.
    // A write is committed only after all 8 data bits have arrived.
    always @(posedge SCLK or negedge spi_reset_n) begin
        if (!spi_reset_n) begin
            spi_phase  <= PH_OPCODE;
            bit_count  <= 3'd0;
            rx_shift   <= 8'h00;
            opcode     <= 8'h00;
            address    <= 8'h00;
            read_active <= 1'b0;
        end else begin
            rx_shift <= rx_byte_next;

            if (byte_done) begin
                bit_count <= 3'd0;
                case (spi_phase)
                    PH_OPCODE: begin
                        opcode    <= rx_byte_next;
                        spi_phase <= PH_ADDRESS;
                    end

                    PH_ADDRESS: begin
                        address     <= rx_byte_next;
                        spi_phase   <= PH_DATA;
                        read_active <= (opcode == OP_READ);
                    end

                    PH_DATA: begin
                        read_active <= 1'b0;
                        spi_phase <= PH_IGNORE;
                    end

                    default: begin
                        spi_phase <= PH_IGNORE;
                        read_active <= 1'b0;
                    end
                endcase
            end else begin
                bit_count <= bit_count + 3'd1;
            end
        end
    end


    // Operand registers are retained across SPI transactions. They reset only
    // on hardware RESET_N, not when CS_N returns high.
    always @(posedge SCLK or negedge RESET_N) begin
        if (!RESET_N) begin
            a0_reg <= 8'sd0;
            a1_reg <= 8'sd0;
            w0_reg <= 4'sd0;
            w1_reg <= 4'sd0;
        end else if (write_data_commit && !busy) begin
            case (address)
                ADDR_A0: a0_reg <= $signed(rx_byte_next);
                ADDR_W0: w0_reg <= $signed(rx_byte_next[3:0]);
                ADDR_A1: a1_reg <= $signed(rx_byte_next);
                ADDR_W1: w1_reg <= $signed(rx_byte_next[3:0]);
                default: ;
            endcase
        end
    end

    // MAC pipeline: START edge -> Stage 1 capture -> Stage 2 accumulator update.
    // It continues whenever SCLK toggles, regardless of CS_N.
    always @(posedge SCLK or negedge RESET_N) begin
        if (!RESET_N) begin
            mac_state       <= MAC_IDLE;
            partial_sum_reg <= 13'sd0;
            accumulator_reg <= 32'sd0;
            done_reg        <= 1'b0;
        end else begin
            case (mac_state)
                MAC_IDLE: begin
                    if (clear_commit) begin
                        accumulator_reg <= 32'sd0;
                        done_reg <= 1'b0;
                    end else if (start_commit) begin
                        done_reg <= 1'b0;
                        mac_state <= MAC_STAGE1;
                    end
                end

                MAC_STAGE1: begin
                    partial_sum_reg <= $signed(partial_sum_comb);
                    mac_state <= MAC_STAGE2;
                end

                MAC_STAGE2: begin
                    accumulator_reg <= $signed(accumulator_sum);
                    done_reg <= 1'b1;
                    mac_state <= MAC_IDLE;
                end

                default: begin
                    mac_state <= MAC_IDLE;
                    done_reg <= 1'b0;
                end
            endcase
        end
    end

    // SPI Mode 0 transmit shift register. Data is advanced after each rising
    // sample edge; MISO is launched on falling SCLK edges.
    reg [7:0] tx_shift;
    always @(posedge SCLK or negedge spi_reset_n) begin
        if (!spi_reset_n) begin
            tx_shift <= 8'h00;
        end else if (byte_done && (spi_phase == PH_ADDRESS)) begin
            if (opcode == OP_READ)
                tx_shift <= read_register(rx_byte_next);
            else
                tx_shift <= 8'h00;
        end else if (read_active && (spi_phase == PH_DATA)) begin
            tx_shift <= {tx_shift[6:0], 1'b0};
        end
    end

    // The SCL core library's supplied sequential cells are positive-edge
    // triggered. This falling-edge behavior may map to an inverted SCLK
    // branch; validate the mapped clock and output timing in STA.
    always @(negedge SCLK or negedge spi_reset_n) begin
        if (!spi_reset_n)
            MISO <= 1'b0;
        else if (read_active)
            MISO <= tx_shift[7];
        else
            MISO <= 1'b0;
    end
endmodule
