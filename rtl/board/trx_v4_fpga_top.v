`default_nettype none
// trx_v4_fpga_top: board trx_v4_fpga. iCE40UP5K beside the STM32: audio converter in, hf_core, SPI to the STM32 (see spi_slave, SCK up to 4 MHz).
//
// Clock 24.576 MHz from the oscillator, 96 kHz samples. The tuner puts out 96000 / 10 = 9600 samples per second.
// Waterfall: 1024 samples from before the tuner, re:im, at 7000 to 7FFC. Writing 8000 takes new ones, reading it says how many are there.
// HAS picks the blocks of hf_core, the small chip does not take all of them; the default is what loads a processor most: tuner, LDPC and Viterbi.
// The errors of the core raise irq. Pins: trx_v4_fpga.pcf.
module trx_v4_fpga_top #(
    parameter [14:0] HAS = 15'h0091
) (
    input  wire clk,
    input  wire spi_sck,
    input  wire spi_cs_n,
    input  wire spi_mosi,
    output wire spi_miso,
    output wire irq,
    output wire i2s_scki,
    output wire i2s_bck,
    output wire i2s_lrck,
    input  wire i2s_dout
);
    // the registers of the chip start at zero
    reg [3:0] up;
    initial up = 4'd0;
    always @(posedge clk) if (~up[3]) up <= up + 1'b1;
    wire rst = ~up[3];

    wire x_vld;
    wire signed [15:0] x_re, x_im;
    i2s_iq_rx u_i2s (
        .clk(clk), .rst(rst), .i2s_scki(i2s_scki), .i2s_bck(i2s_bck), .i2s_lrck(i2s_lrck), .i2s_dout(i2s_dout), .iq_valid(x_vld), .iq_re(x_re),
        .iq_im(x_im)
    );

    wire req, we, ack, wr_en, rd_en, miso;
    wire [15:0] addr, r_addr;
    wire [31:0] wdata, rdata, r_wdata, r_q, core_q, snap_q;
    spi_slave u_spi (
        .clk(clk), .rst(rst), .spi_sck(spi_sck), .spi_cs_n(spi_cs_n), .spi_mosi(spi_mosi), .spi_miso(miso), .req(req), .we(we), .addr(addr),
        .wdata(wdata), .ack(ack), .rdata(rdata)
    );
    // the line is shared with the programming of the chip
    assign spi_miso = spi_cs_n ? 1'bz : miso;
    reg_port #(.AW(16), .RD_LAT(2), .CDC(0)) u_port (
        .clk(clk), .rst(rst), .req(req), .we(we), .addr(addr), .wdata(wdata), .ack(ack), .rdata(rdata), .core_clk(clk), .ready(~rst),
        .wr_en(wr_en), .rd_en(rd_en), .core_addr(r_addr), .core_wdata(r_wdata), .core_rdata(r_q)
    );
    wire [10:0] snap_n;
    iq_snapshot #(.AW(10)) u_snap (
        .clk(clk), .rst(rst), .start(wr_en & (r_addr == 16'h8000)), .in_valid(x_vld), .in_data({x_re, x_im}), .count(snap_n),
        .raddr(r_addr[11:2]), .rdata(snap_q)
    );
    // the port keeps the address until the word is taken
    assign r_q = (r_addr[15:12] == 4'h7) ? snap_q : (r_addr == 16'h8000) ? {21'd0, snap_n} : core_q;
    hf_core #(.HAS(HAS), .LO_PERIOD(64), .DOWN(10), .N_DDC(111), .PAR_DDC(0)) u_core (
        .clk(clk), .rst(rst), .wr_en(wr_en), .wr_addr(r_addr), .wr_data(r_wdata), .rd_en(rd_en), .rd_addr(r_addr), .rd_data(core_q), .irq(irq),
        .in_valid(x_vld), .in_re(x_re), .in_im(x_im), .tx_valid(1'b0), .tx_re(16'd0), .tx_im(16'd0), .tx_out_valid(), .tx_rf_re(),
        .tx_rf_im(), .tx_polar_env(), .tx_polar_phase()
    );
endmodule
