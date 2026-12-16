`timescale 1ns / 1ps
`default_nettype none

// gb_board_io against behavioral models of the two chains (32 bits each).
//   iverilog -g2005 -o tb.vvp gb_board_io_tb.v ../bsp/gb_board_io.v && vvp tb.vvp
module gb_board_io_tb;
    reg clk = 0, rst = 1;
    always #41.667 clk = ~clk;          // 12 MHz

    wire [15:0] sw; wire [4:0] btn; wire [3:0] key_row; wire [1:0] enc, dip, ext; wire enc_sw;
    reg  [15:0] led = 0; reg [7:0] seg = 0; reg [3:0] digit_sel = 0, key_col = 0;
    wire sout_din, sout_sclk, sout_rclk, sin_shld, sin_sclk;
    wire sin_dout;

    gb_board_io dut (
        .clk(clk), .rst(rst),
        .sw(sw), .btn(btn), .key_row(key_row), .enc(enc), .enc_sw(enc_sw), .dip(dip), .ext(ext),
        .led(led), .seg(seg), .digit_sel(digit_sel), .key_col(key_col),
        .sout_din(sout_din), .sout_sclk(sout_sclk), .sout_rclk(sout_rclk),
        .sin_shld(sin_shld), .sin_sclk(sin_sclk), .sin_dout(sin_dout)
    );

    // 4x595: shift on SRCLK rise (bit 0 in, toward 31), storage on RCLK rise.
    reg [31:0] sr = 0, q = 0;
    always @(posedge sout_sclk) sr <= {sr[30:0], sout_din};
    always @(posedge sout_rclk) q <= sr;

    // 4x165: parallel load while SH/LD is low; shift toward 31 on CLK rise; QH = bit 31.
    reg [31:0] d = 0, pr = 0;
    always @(posedge sin_sclk or negedge sin_shld)
        if (!sin_shld) pr <= d;
        else pr <= {pr[30:0], 1'b0};
    assign sin_dout = pr[31];

    integer errors = 0;
    task check(input [31:0] got, input [31:0] want, input [8*16-1:0] what);
        if (got !== want) begin
            errors = errors + 1;
            $display("FAIL %0s: got %h, want %h", what, got, want);
        end
    endtask

    // Expected chain images, written from the schematic's bit map (see gb_board_io.v header).
    function [31:0] out_img(input [15:0] l, input [7:0] s, input [3:0] ds, input [3:0] kc);
        out_img = {l, ~s[0], ~s[1], ~s[2], ~s[3], ~s[4], ~s[5], ~s[6], ~s[7], ~ds, kc};
    endfunction
    function [31:0] in_user(input [31:0] dd);   // what the ports should show for 165 image dd
        in_user = {dd[15:0], dd[19:16], dd[21:20], dd[22], dd[25:24],
                   dd[26], dd[27], dd[28], dd[29], dd[30], dd[31], dd[23]};
    endfunction

    localparam FRAME = 66 * 4 * 83.333;
    initial begin
        #200 rst = 0;
        // Pattern 1 (seg 8'h3F = digit "0": A..F on, G and DP off)
        led = 16'hA55A; seg = 8'h3F; digit_sel = 4'b0100; key_col = 4'b0010;
        d = 32'hC3A5_BEEF;
        #(3 * FRAME);
        check(q, out_img(led, seg, digit_sel, key_col), "out chain");
        check(q[15:8], 8'b0000_0011, "seg A..F low");
        check({sw, key_row, enc, enc_sw, ext, btn, dip}, in_user(d), "in chain");
        // Pattern 2: every bit flips
        led = ~led; seg = ~seg; digit_sel = ~digit_sel; key_col = ~key_col; d = ~d;
        #(3 * FRAME);
        check(q, out_img(led, seg, digit_sel, key_col), "out chain 2");
        check({sw, key_row, enc, enc_sw, ext, btn, dip}, in_user(d), "in chain 2");
        if (errors == 0) $display("PASS");
        else $display("FAIL (%0d)", errors);
        $finish;
    end
endmodule
