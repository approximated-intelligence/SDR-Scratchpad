`default_nettype none
// rx_node_digital_top: boards rx_node_digital_3 and _4. AD9251 converters (14 bits, two's complement by their straps, 50 MS/s, parallel CMOS), one
// channel per antenna, N_ANT of them. d: channel 1 lowest, called D1, D2, ... in src/library/blocks/zynq_soc.py; the constraint file of the board does the rest.
//
// All converters get the same clock, so all channels are taken with DCO1, the only one on a clock pin of its own. The data are stable around the rising edge;
// CAPTURE_FALL = 1 takes them at the falling one. An over-range word is left as it is, the converter clips.
// Core clock: 50 MHz * 16 / 5 = 160 MHz.
// T2 = 1 with LOG2_N = 14 or 15 builds the DVB-T2 receiver for 16K or 32K in the place of the DVB-T receiver, see broadcast_core. 32K has no room for
// the copy of the received signal: T2_COPY = 0, its signal pair cannot go to the filter.
// It needs the room of the chip: with T2 the tuners are folded, so their taps have to be symmetric, and complex products take three multipliers.
module rx_node_digital_top #(
    parameter N_ANT        = 3,
    parameter N_LE         = 5,
    parameter [7:0] HAS    = (N_ANT > 3) ? 8'hE6 : 8'hE7,
    parameter CAPTURE_FALL = 0,
    parameter T2           = 0,
    parameter LOG2_N       = 13,
    parameter T2_COPY      = (LOG2_N < 15),
    parameter FOLD         = (T2 != 0),
    parameter PAR_DDC      = (FOLD != 0) ? 3 : 5,
    parameter MUL3         = (T2 != 0)
) (
    input  wire [14*N_ANT-1:0] d,
    input  wire        dco1,
    input  wire        rf_sdo,
    input  wire [N_LE:1] lock,
    input  wire        usb_sck,
    input  wire        usb_cs_n,
    input  wire        usb_mosi,
    output wire        usb_miso,
    output wire        usb_tx,
    input  wire        usb_rx,
    input  wire        ext10m,
    input  wire        pps,
    output wire        rf_sck,
    output wire        rf_sdi,
    output wire        rf_latch,
    output wire        rf_oe_n,
    output wire [N_LE:1] le,
    output wire [ 2:1] led
);
    wire dco_i, dco, fb, fb_g, clk_i, clk, locked, clk_reset;
    IBUF u_ib (.I(dco1), .O(dco_i));
    BUFG u_bd (.I(dco_i), .O(dco));
    MMCME2_BASE #(
        .CLKIN1_PERIOD(20.0), .CLKFBOUT_MULT_F(16.0), .DIVCLK_DIVIDE(1), .CLKOUT0_DIVIDE_F(5.0)
    ) u_mmcm (
        .CLKIN1(dco_i), .CLKFBIN(fb_g), .CLKFBOUT(fb), .CLKFBOUTB(), .CLKOUT0(clk_i), .CLKOUT0B(), .CLKOUT1(), .CLKOUT1B(), .CLKOUT2(),
        .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(), .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked), .PWRDWN(1'b0), .RST(clk_reset)
    );
    BUFG u_bf (.I(fb), .O(fb_g));
    BUFG u_bc (.I(clk_i), .O(clk));

    // registers in the I/O cells
    (* IOB = "TRUE" *) reg [14*N_ANT-1:0] pin;
    reg [14*N_ANT-1:0] word;
    generate
        if (CAPTURE_FALL != 0) begin : g_fall
            always @(negedge dco) pin <= d;
        end else begin : g_rise
            always @(posedge dco) pin <= d;
        end
    endgenerate
    always @(posedge dco) word <= pin;

    rx_node_shell #(.ID(32'h44494730 + N_ANT), .HAS(HAS), .T2(T2), .LOG2_N(LOG2_N), .T2_COPY(T2_COPY), .N_ANT(N_ANT), .N_LE(N_LE), .LO_PERIOD(125), .FOLD(FOLD), .PAR_DDC(PAR_DDC),
        .MUL3(MUL3)) u_shell (
        .adc_clk(dco), .adc(word), .clk(clk), .clk_ok(locked), .clk_reset(clk_reset), .adc_delay(), .rf_sck(rf_sck), .rf_sdi(rf_sdi),
        .rf_sdo(rf_sdo), .rf_latch(rf_latch), .rf_oe_n(rf_oe_n), .le(le), .lock(lock),
        .led(led), .usb_sck(usb_sck), .usb_cs_n(usb_cs_n), .usb_mosi(usb_mosi), .usb_miso(usb_miso), .usb_tx(usb_tx),
        .usb_rx(usb_rx), .ext10m(ext10m), .pps(pps), .core_rst(), .add_wr_en(), .add_rd_en(), .add_addr(), .add_wdata(), .add_rdata(32'd0), .add_irq(1'b0),
        .fir_on(), .fir_len(), .fir_moved(), .fir_take(), .fir_x(), .fir_valid(), .fir_e(), .fir_tag(), .fir_live(), .m_awaddr(32'd0),
        .m_awvalid(1'b0), .m_awready(), .m_wdata(64'd0), .m_wlast(1'b0), .m_wvalid(1'b0), .m_wready(), .m_bresp(), .m_bvalid(), .m_bready(1'b0)
    );
endmodule
