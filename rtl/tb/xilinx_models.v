`default_nettype none
`timescale 1ns / 1ps
// The Xilinx cells of the receiver boards for simulation, only what the tops use. The delay of an input delay cell is one tap = 78 ps.
module BUFG (
    input  wire I,
    output wire O
);
    assign O = I;
endmodule

module IBUF (
    input  wire I,
    output wire O
);
    assign O = I;
endmodule

module IBUFDS (
    input  wire I,
    input  wire IB,
    output reg  O
);
    // stays where it was while both lines are equal
    always @(I or IB) if (I != IB) O = I;
endmodule

module IDDR #(
    parameter DDR_CLK_EDGE = "OPPOSITE_EDGE"
) (
    input  wire C,
    input  wire CE,
    input  wire D,
    input  wire R,
    input  wire S,
    output reg  Q1,
    output reg  Q2
);
    always @(posedge C) Q1 <= D;
    always @(negedge C) Q2 <= D;
endmodule

module IDELAYCTRL (
    input  wire REFCLK,
    input  wire RST,
    output wire RDY
);
    assign RDY = ~RST;
endmodule

module IDELAYE2 #(
    parameter IDELAY_TYPE           = "FIXED",
    parameter DELAY_SRC             = "IDATAIN",
    parameter IDELAY_VALUE          = 0,
    parameter REFCLK_FREQUENCY      = 200.0,
    parameter HIGH_PERFORMANCE_MODE = "FALSE"
) (
    input  wire       C,
    input  wire       LD,
    input  wire [4:0] CNTVALUEIN,
    input  wire       IDATAIN,
    output reg        DATAOUT,
    output wire [4:0] CNTVALUEOUT,
    input  wire       DATAIN,
    input  wire       CE,
    input  wire       INC,
    input  wire       CINVCTRL,
    input  wire       LDPIPEEN,
    input  wire       REGRST
);
    reg [4:0] tap = IDELAY_VALUE;
    assign CNTVALUEOUT = tap;
    always @(posedge C) if (LD) tap <= CNTVALUEIN;
    always @(IDATAIN) DATAOUT <= #(tap * 0.078 + 0.6) IDATAIN;
endmodule

module MMCME2_BASE #(
    parameter real CLKIN1_PERIOD    = 10.0,
    parameter real CLKFBOUT_MULT_F  = 5.0,
    parameter real CLKOUT0_DIVIDE_F = 1.0,
    parameter      DIVCLK_DIVIDE    = 1,
    parameter      CLKOUT1_DIVIDE   = 1
) (
    input  wire CLKIN1,
    input  wire CLKFBIN,
    output wire CLKFBOUT,
    output wire CLKFBOUTB,
    output reg  CLKOUT0,
    output wire CLKOUT0B,
    output reg  CLKOUT1,
    output wire CLKOUT1B,
    output wire CLKOUT2,
    output wire CLKOUT2B,
    output wire CLKOUT3,
    output wire CLKOUT3B,
    output wire CLKOUT4,
    output wire CLKOUT5,
    output wire CLKOUT6,
    output reg  LOCKED,
    input  wire PWRDWN,
    input  wire RST
);
    localparam real UNIT = CLKIN1_PERIOD * DIVCLK_DIVIDE / CLKFBOUT_MULT_F / 2;
    assign CLKFBOUT = CLKIN1;
    integer seen;
    initial begin
        CLKOUT0 = 0;
        CLKOUT1 = 0;
        LOCKED  = 0;
        seen    = 0;
    end
    always @(posedge CLKIN1 or posedge RST)
        if (RST) begin
            seen   <= 0;
            LOCKED <= 0;
        end else if (seen < 20) seen <= seen + 1;
        else LOCKED <= 1;
    // without the input clock nothing runs, as on the board after power-up
    always #(UNIT * CLKOUT0_DIVIDE_F) if (seen > 10) CLKOUT0 = ~CLKOUT0;
    always #(UNIT * CLKOUT1_DIVIDE) if (seen > 10) CLKOUT1 = ~CLKOUT1;
endmodule

// The processor: 100 MHz clock, tasks for register accesses over GP0, a memory of 1 MB at 0x100000 behind HP0 and another one behind HP1.
module PS7 (
    output wire [ 3:0] FCLKCLK,
    output wire [ 3:0] FCLKRESETN,
    input  wire [ 3:0] FCLKCLKTRIGN,
    input  wire [19:0] IRQF2P,
    output wire        EMIOUART1TX,
    input  wire        EMIOUART1RX,
    input  wire        EMIOUART1CTSN,
    input  wire        EMIOUART1DCDN,
    input  wire        EMIOUART1DSRN,
    input  wire        EMIOUART1RIN,
    input  wire        MAXIGP0ACLK,
    output reg  [31:0] MAXIGP0AWADDR,
    output wire [11:0] MAXIGP0AWID,
    output reg         MAXIGP0AWVALID,
    input  wire        MAXIGP0AWREADY,
    output reg  [31:0] MAXIGP0WDATA,
    output wire        MAXIGP0WLAST,
    output reg         MAXIGP0WVALID,
    input  wire        MAXIGP0WREADY,
    input  wire [11:0] MAXIGP0BID,
    input  wire [ 1:0] MAXIGP0BRESP,
    input  wire        MAXIGP0BVALID,
    output reg         MAXIGP0BREADY,
    output reg  [31:0] MAXIGP0ARADDR,
    output wire [11:0] MAXIGP0ARID,
    output reg  [ 3:0] MAXIGP0ARLEN,
    output reg         MAXIGP0ARVALID,
    input  wire        MAXIGP0ARREADY,
    input  wire [31:0] MAXIGP0RDATA,
    input  wire [11:0] MAXIGP0RID,
    input  wire [ 1:0] MAXIGP0RRESP,
    input  wire        MAXIGP0RLAST,
    input  wire        MAXIGP0RVALID,
    output reg         MAXIGP0RREADY,
    input  wire        SAXIHP0ACLK,
    input  wire [31:0] SAXIHP0AWADDR,
    input  wire [ 5:0] SAXIHP0AWID,
    input  wire [ 3:0] SAXIHP0AWLEN,
    input  wire [ 1:0] SAXIHP0AWSIZE,
    input  wire [ 1:0] SAXIHP0AWBURST,
    input  wire [ 3:0] SAXIHP0AWCACHE,
    input  wire [ 2:0] SAXIHP0AWPROT,
    input  wire [ 1:0] SAXIHP0AWLOCK,
    input  wire [ 3:0] SAXIHP0AWQOS,
    input  wire        SAXIHP0AWVALID,
    output wire        SAXIHP0AWREADY,
    input  wire [63:0] SAXIHP0WDATA,
    input  wire [ 5:0] SAXIHP0WID,
    input  wire [ 7:0] SAXIHP0WSTRB,
    input  wire        SAXIHP0WLAST,
    input  wire        SAXIHP0WVALID,
    output wire        SAXIHP0WREADY,
    input  wire        SAXIHP0WRISSUECAP1EN,
    output wire [ 1:0] SAXIHP0BRESP,
    output reg         SAXIHP0BVALID,
    input  wire        SAXIHP0BREADY,
    input  wire        SAXIHP0ARVALID,
    input  wire        SAXIHP0RREADY,
    input  wire        SAXIHP0RDISSUECAP1EN,
    input  wire        SAXIHP1ACLK,
    input  wire [31:0] SAXIHP1AWADDR,
    input  wire [ 5:0] SAXIHP1AWID,
    input  wire [ 3:0] SAXIHP1AWLEN,
    input  wire [ 1:0] SAXIHP1AWSIZE,
    input  wire [ 1:0] SAXIHP1AWBURST,
    input  wire [ 3:0] SAXIHP1AWCACHE,
    input  wire [ 2:0] SAXIHP1AWPROT,
    input  wire [ 1:0] SAXIHP1AWLOCK,
    input  wire [ 3:0] SAXIHP1AWQOS,
    input  wire        SAXIHP1AWVALID,
    output wire        SAXIHP1AWREADY,
    input  wire [63:0] SAXIHP1WDATA,
    input  wire [ 5:0] SAXIHP1WID,
    input  wire [ 7:0] SAXIHP1WSTRB,
    input  wire        SAXIHP1WLAST,
    input  wire        SAXIHP1WVALID,
    output wire        SAXIHP1WREADY,
    input  wire        SAXIHP1WRISSUECAP1EN,
    output wire [ 1:0] SAXIHP1BRESP,
    output reg         SAXIHP1BVALID,
    input  wire        SAXIHP1BREADY,
    input  wire        SAXIHP1ARVALID,
    input  wire        SAXIHP1RREADY,
    input  wire        SAXIHP1RDISSUECAP1EN
);
    reg fclk, rstn;
    initial begin
        fclk = 0;
        rstn = 0;
        #200 rstn = 1;
    end
    always #5 fclk = ~fclk;
    assign FCLKCLK      = {3'd0, fclk};
    assign FCLKRESETN   = {4{rstn}};
    assign EMIOUART1TX  = EMIOUART1RX;
    assign MAXIGP0AWID  = 12'h5A5;
    assign MAXIGP0ARID  = 12'h3C3;
    assign MAXIGP0WLAST = 1'b1;
    initial {MAXIGP0AWVALID, MAXIGP0WVALID, MAXIGP0BREADY, MAXIGP0ARVALID, MAXIGP0RREADY, SAXIHP0BVALID, SAXIHP1BVALID} = 7'd0;

    task write;
        input [31:0] address, value;
        begin
            @(posedge fclk);
            #1 MAXIGP0AWADDR = address;
            MAXIGP0WDATA   = value;
            MAXIGP0AWVALID = 1;
            while (!MAXIGP0AWREADY) #10;
            #10 MAXIGP0AWVALID = 0;
            MAXIGP0WVALID = 1;
            while (!MAXIGP0WREADY) #10;
            #10 MAXIGP0WVALID = 0;
            MAXIGP0BREADY = 1;
            while (!MAXIGP0BVALID) #10;
            if (MAXIGP0BID != MAXIGP0AWID) $display("FAIL write id");
            #10 MAXIGP0BREADY = 0;
        end
    endtask

    // reads n words, 1 to 16, into got
    reg [31:0] got[0:15];
    task read;
        input [31:0] address;
        input integer n;
        integer i;
        begin
            @(posedge fclk);
            #1 MAXIGP0ARADDR = address;
            MAXIGP0ARLEN   = n - 1;
            MAXIGP0ARVALID = 1;
            while (!MAXIGP0ARREADY) #10;
            #10 MAXIGP0ARVALID = 0;
            MAXIGP0RREADY = 1;
            for (i = 0; i < n; i = i + 1) begin
                while (!MAXIGP0RVALID) #10;
                got[i] = MAXIGP0RDATA;
                if (MAXIGP0RLAST != (i == n - 1) || MAXIGP0RID != MAXIGP0ARID) $display("FAIL read burst");
                #10;
            end
            MAXIGP0RREADY = 0;
        end
    endtask

    // memory port with pauses
    reg [63:0] mem[0:131071];
    reg [31:0] at;
    reg [3:0] beat;
    reg open;
    reg [7:0] dice;
    initial begin
        open = 0;
        beat = 0;
        dice = 1;
    end
    assign SAXIHP0AWREADY = ~open & dice[0];
    assign SAXIHP0WREADY  = open & (dice[1] | dice[4]);
    assign SAXIHP0BRESP   = 2'b00;
    always @(posedge SAXIHP0ACLK) begin
        dice <= {dice[6:0], dice[7] ^ dice[5] ^ dice[4] ^ dice[3]};
        if (SAXIHP0AWVALID & SAXIHP0AWREADY) begin
            open <= 1;
            at   <= SAXIHP0AWADDR;
            beat <= 0;
            if (SAXIHP0AWLEN != 15 || SAXIHP0AWADDR[6:0] != 0) $display("FAIL burst address");
        end
        if (SAXIHP0WVALID & SAXIHP0WREADY) begin
            mem[at[19:3]] <= SAXIHP0WDATA;
            at            <= at + 8;
            beat          <= beat + 1'b1;
            if (SAXIHP0WLAST != (beat == 15)) $display("FAIL last word");
            if (SAXIHP0WLAST) begin
                open          <= 0;
                SAXIHP0BVALID <= 1;
            end
        end
        if (SAXIHP0BVALID & SAXIHP0BREADY) SAXIHP0BVALID <= 0;
    end

    // the same again behind HP1
    reg [63:0] mem_1[0:131071];
    reg [31:0] at_1;
    reg [3:0] beat_1;
    reg open_1;
    reg [7:0] dice_1;
    initial begin
        open_1 = 0;
        beat_1 = 0;
        dice_1 = 1;
    end
    assign SAXIHP1AWREADY = ~open_1 & dice_1[0];
    assign SAXIHP1WREADY  = open_1 & (dice_1[1] | dice_1[4]);
    assign SAXIHP1BRESP   = 2'b00;
    always @(posedge SAXIHP1ACLK) begin
        dice_1 <= {dice_1[6:0], dice_1[7] ^ dice_1[5] ^ dice_1[4] ^ dice_1[3]};
        if (SAXIHP1AWVALID & SAXIHP1AWREADY) begin
            open_1 <= 1;
            at_1   <= SAXIHP1AWADDR;
            beat_1 <= 0;
            if (SAXIHP1AWLEN != 15 || SAXIHP1AWADDR[6:0] != 0) $display("FAIL burst address");
        end
        if (SAXIHP1WVALID & SAXIHP1WREADY) begin
            mem_1[at_1[19:3]] <= SAXIHP1WDATA;
            at_1            <= at_1 + 8;
            beat_1          <= beat_1 + 1'b1;
            if (SAXIHP1WLAST != (beat_1 == 15)) $display("FAIL last word");
            if (SAXIHP1WLAST) begin
                open_1          <= 0;
                SAXIHP1BVALID <= 1;
            end
        end
        if (SAXIHP1BVALID & SAXIHP1BREADY) SAXIHP1BVALID <= 0;
    end
endmodule
