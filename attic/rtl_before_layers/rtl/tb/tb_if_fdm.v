`timescale 1ns / 1ps
module tb_if_fdm;
    reg adc_clk = 0;
    reg clk = 0;
    reg ft_clk = 0;
    reg rst = 1;
    reg ft_txe_n = 0;
    always #6 adc_clk = ~adc_clk;
    always #3 clk = ~clk;
    always #5 ft_clk = ~ft_clk;

    reg [15:0] awaddr = 0;
    reg [15:0] araddr = 0;
    reg [31:0] wdata = 0;
    reg awvalid = 0;
    reg wvalid = 0;
    reg arvalid = 0;
    wire awready;
    wire wready;
    wire bvalid;
    wire arready;
    wire rvalid;
    wire irq;
    wire ft_wr_n;
    wire [31:0] rdata;
    wire [31:0] ft_data;
    wire [1:0] bresp;
    wire [1:0] rresp;
    reg signed [13:0] a = 0;
    reg signed [13:0] b = 0;
    reg signed [13:0] c = 0;

    if_fdm_streamer #(.N_ANT(3), .PAR_NULL(9), .BYPASS_BF(0), .OF_EXT_MEM(0), .LO_PERIOD(5), .DOWN(2), .N_DDC(15), .PAR_DDC(4), .L_SUM(32), .REC_AW(6)) dut (
        .adc_clk(adc_clk), .adc_a(a), .adc_b(b), .adc_c(c), .adc_or(3'd0),
        .clk(clk), .rst(rst), .ft_clk(ft_clk), .ft_txe_n(ft_txe_n), .ft_wr_n(ft_wr_n), .ft_data(ft_data),
        .s_awaddr(awaddr), .s_awvalid(awvalid), .s_awready(awready), .s_wdata(wdata), .s_wvalid(wvalid),
        .s_wready(wready), .s_bresp(bresp), .s_bvalid(bvalid), .s_bready(1'b1), .s_araddr(araddr),
        .s_arvalid(arvalid), .s_arready(arready), .s_rdata(rdata), .s_rresp(rresp), .s_rvalid(rvalid),
        .s_rready(1'b1), .irq(irq)
    );

    task axil_wr(input [15:0] addr, input [31:0] val);
        begin
            @(negedge clk); awaddr = addr; wdata = val; awvalid = 1; wvalid = 1; #1;
            while (!awready) begin @(negedge clk); #1; end
            @(negedge clk); awvalid = 0; wvalid = 0;
            while (bvalid) @(negedge clk);
        end
    endtask

    reg [31:0] rval;
    task axil_rd(input [15:0] addr);
        begin
            @(negedge clk); araddr = addr; arvalid = 1; #1;
            while (!arready) begin @(negedge clk); #1; end
            @(negedge clk); arvalid = 0;
            while (!rvalid) @(negedge clk);
            rval = rdata;
        end
    endtask

    integer i;
    integer usb_words = 0;
    integer gap_words = 0;
    always @(posedge ft_clk) if (!ft_wr_n && !ft_txe_n) begin
        usb_words <= usb_words + 1;
        if (ft_data[31:30] == 2'b01) gap_words <= gap_words + 1;
    end

    initial begin
        repeat (10) @(negedge clk); rst = 0;
        axil_rd(16'h0000);
        if (rval !== 32'h4946444D) begin $display("FAIL ID: %h", rval); $finish; end
        for (i = 0; i < 5; i = i + 1) begin
            axil_wr(i == 0 ? 16'h0010 : 16'h0014, 32'h00007FFF);
            axil_wr(i == 0 ? 16'h0110 : 16'h0114, 32'h00007FFF);
        end
        for (i = 0; i < 15; i = i + 1) begin
            axil_wr(i == 0 ? 16'h0018 : 16'h001C, i == 7 ? 32'd131071 : 32'd0);
            axil_wr(i == 0 ? 16'h0118 : 16'h011C, i == 7 ? 32'd131071 : 32'd0);
        end
        axil_wr(16'h0020, {5'd17, 18'd131072}); axil_wr(16'h0120, {5'd17, 18'd131072});
        for (i = 0; i < 12; i = i + 1) begin
            axil_wr(i == 0 ? 16'h0030 : 16'h0034, (i < 6 && i % 2 == 0) ? 32'd65536 : 32'd0);
            axil_wr(i == 0 ? 16'h0130 : 16'h0134, (i < 6 && i % 2 == 0) ? 32'd65536 : 32'd0);
        end
        axil_wr(16'h0038, 1); axil_wr(16'h0138, 1);
        axil_wr(16'h000C, 32'h7);
        axil_wr(16'h0004, 32'b0000011);
        for (i = 0; i < 400; i = i + 1) begin
            @(negedge adc_clk);
            a <= 14'sd2000; b <= -14'sd1000; c <= -14'sd1000;
            if (i == 200) ft_txe_n <= 1;
            if (i == 320) ft_txe_n <= 0;
        end
        repeat (60) @(negedge clk);
        axil_rd(16'h0038);
        if (!rval[0] || !irq) begin $display("FAIL COV/IRQ: %h irq=%b", rval, irq); $finish; end
        axil_rd(16'h0040);
        if (rval == 0) begin $display("FAIL |z0|^2 == 0"); $finish; end
axil_wr(16'h0208, 32'd131071);
axil_wr(16'h0214, 32'd131071);
for (i = 0; i < 894; i = i + 1) axil_wr(16'h0214, 32'd0);
for (i = 0; i < 512; i = i + 1) begin
    if (i == 0) axil_wr(16'h0208, 32'h0001FFFF);
    axil_wr(16'h021C, 32'h0001FFFF);
end
axil_wr(16'h0004, 32'h9F);
axil_wr(16'h0220, 32'd1);
for (i = 0; i < 125000; i = i + 1) begin
    @(negedge adc_clk);
    a <= (i[3] ? 14'sd1500 : -14'sd1500);
    b <= 14'sd0;
    c <= 14'sd0;
end
repeat (8000) @(negedge clk);
axil_rd(16'h0218);
if (rval == 0) begin $display("FAIL DAB MER REF == 0"); $finish; end
$display("PASS DAB+MER: usb_words=%0d dab_mer_ref=%0d", usb_words, rval);
        $display("PASS BASE: usb_words=%0d gap_words=%0d |z0|^2=%0d", usb_words, gap_words, rval);
        $finish;
    end
endmodule
