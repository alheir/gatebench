`default_nettype none

// gb_board_io: the board's slow I/O behind the two scan chains, as parallel ports.
//
// Bit maps taken from the schematic netlist (hardware/, 2026-11-29). Bit 0 is the last bit shifted.
//   Output chain SOUT_DIN -> 595_1 -> 595_2 -> 595_3 -> 595_4, MSB first:
//     31..16 led[15:0] (595_4, 595_3; LEDn = led[n-1])
//     15..8  segments A,B,C,D,E,F,G,DP (595_2 QH..QA), so the port seg = {DP,G,F,E,D,C,B,A} goes out reversed
//     7..4   digit_sel[3:0] (595_1 QH..QE, PNP bases of digits 4..1)
//     3..0   key_col[3:0]   (595_1 QD..QA, keypad columns 4..1)
//   Input chain SER_RET -> 165_2 -> 165_1 -> 165_3 -> 165_4 -> SIN_DOUT, bit 31 (165_4 D7) first:
//     31 dip[1]   30..26 up, down, left, right, center (btn[0..4])   25..24 ext[1:0] (J4)
//     23 dip[0]   22 enc_sw   21..20 enc {B, A}   19..16 key_row[3:0]   15..0 sw[15:0] (SWn = sw[n-1])
//
// User side is active high: seg and digit_sel are inverted here for the common-anode display
// (segment cathodes on the 595, digit anodes through PNPs, both on at 0). key_col goes out as is;
// the rows have pull-downs, so the active column is 1.
//
// One frame: SH/LD low for one tick, 32 bits on both chains at once, then RCLK. A tick is DIV
// clocks, so SCLK = clk / (2 * DIV) and a frame takes 66 * DIV clocks (12 MHz, DIV = 4: 1.5 MHz,
// 45 kHz frames). Inputs update once per frame.
module gb_board_io #(
    parameter DIV = 4
) (
    input  wire        clk,
    input  wire        rst,
    // user side
    output reg  [15:0] sw,
    output reg  [4:0]  btn,
    output reg  [3:0]  key_row,
    output reg  [1:0]  enc,
    output reg         enc_sw,
    output reg  [1:0]  dip,
    output reg  [1:0]  ext,
    input  wire [15:0] led,
    input  wire [7:0]  seg,
    input  wire [3:0]  digit_sel,
    input  wire [3:0]  key_col,
    // pins
    output reg         sout_din,
    output reg         sout_sclk,
    output reg         sout_rclk,
    output reg         sin_shld,
    output reg         sin_sclk,
    input  wire        sin_dout
);
    reg [7:0]  div;
    wire       tick = div == DIV - 1;
    reg [6:0]  step;                    // 0: load; 1..64: two halves per bit; 65: latch
    reg [31:0] so, si;

    always @(posedge clk)
        div <= (rst || tick) ? 8'd0 : div + 8'd1;

    always @(posedge clk)
        if (rst) begin
            step <= 7'd0;
            {sout_din, sout_sclk, sout_rclk, sin_sclk} <= 4'b0000;
            sin_shld <= 1'b1;
        end else if (tick) begin
            step <= step == 7'd65 ? 7'd0 : step + 7'd1;
            if (step == 7'd0) begin
                sout_rclk <= 1'b0;
                sin_shld  <= 1'b0;      // the 165s load while SH/LD is low
                so <= {led, ~seg[0], ~seg[1], ~seg[2], ~seg[3], ~seg[4], ~seg[5], ~seg[6], ~seg[7],
                       ~digit_sel, key_col};
            end else if (step == 7'd65) begin
                {sout_sclk, sin_sclk} <= 2'b00;
                sout_rclk <= 1'b1;      // 595 storage registers take the frame
                sw      <= si[15:0];
                key_row <= si[19:16];
                enc     <= si[21:20];
                enc_sw  <= si[22];
                ext     <= si[25:24];
                btn     <= {si[26], si[27], si[28], si[29], si[30]};  // {C, R, L, D, U}
                dip     <= {si[31], si[23]};
            end else if (step[0]) begin // low half: next bit out
                sin_shld <= 1'b1;
                {sout_sclk, sin_sclk} <= 2'b00;
                sout_din <= so[31];
                so <= {so[30:0], 1'b0};
            end else begin              // high half: both chains shift; sample before the edge
                {sout_sclk, sin_sclk} <= 2'b11;
                si <= {si[30:0], sin_dout};
            end
        end
endmodule
