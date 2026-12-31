`default_nettype none
// rx_node_if_fdm_top: boards rx_node_if_fdm_3 and _4. ADS4145 converters (14 bits, 125 MS/s, DDR LVDS), one per antenna, N_ANT of them.
// d_p, d_m: seven pairs per converter, converter 1 lowest; pair n of a converter carries the bits 2n and 2n + 1.
//
// All converters run on copies of one clock, so all are taken with the clock of the first one; those of the others are not used. Odd bits come with the rising edge, the even bits of the same sample with the falling edge before it. The converter
// centres its data about 1 ns before the edge and the clock gets later on its way through the chip: ADC_DELAY moves the data of each converter
// by 0 to 31 steps of 78 ps, to be found with the test pattern of the converter.
// OFFSET_BINARY = 1 if DFS is strapped high.
// Core clock: 125 MHz * 8 / 6.25 = 160 MHz, delay reference 1000 / 5 = 200 MHz.
// T2 = 1 with LOG2_N = 14 or 15 builds the DVB-T2 receiver for 16K or 32K in the place of the DVB-T receiver, see broadcast_core. 32K has no room for
// the copy of the received signal: T2_COPY = 0, its signal pair cannot go to the filter.
module rx_node_if_fdm_top #(
    parameter N_ANT         = 3,
    parameter N_LE          = 5,
    parameter [7:0] HAS     = (N_ANT > 3) ? 8'hE6 : 8'hE7,
    parameter OFFSET_BINARY = 0,
    parameter T2            = 0,
    parameter LOG2_N        = 13,
    parameter T2_COPY       = (LOG2_N < 15)
) (
    input  wire [7*N_ANT-1:0] d_p,
    input  wire [7*N_ANT-1:0] d_m,
    input  wire       adc1_dco_p,
    input  wire       adc1_dco_m,
    input  wire       rf_sdo,
    input  wire [N_LE:1] lock,
    input  wire       usb_sck,
    input  wire       usb_cs_n,
    input  wire       usb_mosi,
    output wire       usb_miso,
    output wire       usb_tx,
    input  wire       usb_rx,
    input  wire       ext10m,
    input  wire       pps,
    output wire       rf_sck,
    output wire       rf_sdi,
    output wire       rf_latch,
    output wire       rf_oe_n,
    output wire [N_LE:1] le,
    output wire [ 2:1] led
);
    wire dco_i, dco, fb, fb_g, clk_i, clk, ref_i, ref200, locked, clk_reset;
    IBUFDS u_ib (.I(adc1_dco_p), .IB(adc1_dco_m), .O(dco_i));
    BUFG u_bd (.I(dco_i), .O(dco));
    MMCME2_BASE #(
        .CLKIN1_PERIOD(8.0), .CLKFBOUT_MULT_F(8.0), .DIVCLK_DIVIDE(1), .CLKOUT0_DIVIDE_F(6.25), .CLKOUT1_DIVIDE(5)
    ) u_mmcm (
        .CLKIN1(dco_i), .CLKFBIN(fb_g), .CLKFBOUT(fb), .CLKFBOUTB(), .CLKOUT0(clk_i), .CLKOUT0B(), .CLKOUT1(ref_i), .CLKOUT1B(), .CLKOUT2(),
        .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(), .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked), .PWRDWN(1'b0), .RST(clk_reset)
    );
    BUFG u_bf (.I(fb), .O(fb_g));
    BUFG u_bc (.I(clk_i), .O(clk));
    BUFG u_br (.I(ref_i), .O(ref200));
    (* IODELAY_GROUP = "adc" *) IDELAYCTRL u_ref (.REFCLK(ref200), .RST(~locked), .RDY());

    wire [5*N_ANT-1:0] delays;
    (* ASYNC_REG = "TRUE" *) reg [5*N_ANT-1:0] delay_1, delay_2;
    always @(posedge dco) {delay_2, delay_1} <= {delay_1, delays};
    wire [14*N_ANT-1:0] bits;
    reg [14*N_ANT-1:0] word;
    genvar i;
    generate
        for (i = 0; i < 7 * N_ANT; i = i + 1) begin : pair
            wire raw, late, odd, even;
            reg even_1;
            IBUFDS u_i (.I(d_p[i]), .IB(d_m[i]), .O(raw));
            (* IODELAY_GROUP = "adc" *) IDELAYE2 #(
                .IDELAY_TYPE("VAR_LOAD"), .DELAY_SRC("IDATAIN"), .IDELAY_VALUE(0), .REFCLK_FREQUENCY(200.0), .HIGH_PERFORMANCE_MODE("TRUE")
            ) u_d (
                .C(dco), .LD(1'b1), .CNTVALUEIN(delay_2[5*(i/7)+:5]), .IDATAIN(raw), .DATAOUT(late), .CNTVALUEOUT(), .DATAIN(1'b0),
                .CE(1'b0), .INC(1'b0), .CINVCTRL(1'b0), .LDPIPEEN(1'b0), .REGRST(1'b0)
            );
            IDDR #(.DDR_CLK_EDGE("OPPOSITE_EDGE")) u_q (.C(dco), .CE(1'b1), .D(late), .R(1'b0), .S(1'b0), .Q1(odd), .Q2(even));
            always @(posedge dco) even_1 <= even;
            assign bits[2*i]   = even_1;
            assign bits[2*i+1] = odd;
        end
    endgenerate
    wire flip = (OFFSET_BINARY != 0);
    always @(posedge dco) word <= bits ^ {N_ANT{flip, 13'd0}};

    rx_node_shell #(
        .ID(32'h49464430 + N_ANT), .HAS(HAS), .T2(T2), .LOG2_N(LOG2_N), .T2_COPY(T2_COPY), .N_ANT(N_ANT), .N_LE(N_LE), .LO_PERIOD(125), .DOWN(5), .N_DDC(19), .PAR_DDC(4), .UP2(2), .DOWN2(5), .N_DDC2(75), .PAR_DDC2(3),
        .N_TAPS(48), .PAR_FIR(3), .MUL3(T2 != 0)
    ) u_shell (
        .adc_clk(dco), .adc(word), .clk(clk), .clk_ok(locked), .clk_reset(clk_reset), .adc_delay(delays), .rf_sck(rf_sck), .rf_sdi(rf_sdi),
        .rf_sdo(rf_sdo), .rf_latch(rf_latch), .rf_oe_n(rf_oe_n), .le(le), .lock(lock),
        .led(led), .usb_sck(usb_sck), .usb_cs_n(usb_cs_n), .usb_mosi(usb_mosi), .usb_miso(usb_miso), .usb_tx(usb_tx),
        .usb_rx(usb_rx), .ext10m(ext10m), .pps(pps), .core_rst(), .add_wr_en(), .add_rd_en(), .add_addr(), .add_wdata(), .add_rdata(32'd0), .add_irq(1'b0),
        .fir_on(), .fir_len(), .fir_moved(), .fir_take(), .fir_x(), .fir_valid(), .fir_e(), .fir_tag(), .fir_live(), .m_awaddr(32'd0),
        .m_awvalid(1'b0), .m_awready(), .m_wdata(64'd0), .m_wlast(1'b0), .m_wvalid(1'b0), .m_wready(), .m_bresp(), .m_bvalid(), .m_bready(1'b0)
    );
endmodule
