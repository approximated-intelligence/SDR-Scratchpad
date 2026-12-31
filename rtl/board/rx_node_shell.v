`default_nettype none
// rx_node_shell: everything of a receiver board that does not depend on its converters: processor system, register buses, control pins,
// broadcast_core and the recording into memory.
//
// Register map, 64 KiB, the same for the processor (0x40000000) and for the USB bridge (spi_slave):
//   0000 - 7FFF  broadcast_core
//   E000 ID   E004 STATUS clock_ok[0] RF_SDO[1] LOCK1..[15:8]   E008 CLOCK_RESET[0], 1 after start: load the clock synthesizer, then write 0
//   E00C PINS RF_SCK[0] RF_SDI[1] RF_LATCH[2] RF_OE_N[3] LED1[4] LED2[5] LE1..[15:8]      E010 ADC_DELAY, 5 bits per converter
//   E014 RING_BASE  E018 RING_SIZE  E01C RING_ON[0]  E020 bytes written  E024 write failed[0], see axi_ring_writer
//   F000 time of the last second pulse  F004 time of the last reference tick  F008 their counts, see freq_meter
// Without converter clock the core and F000 cannot answer, reads give DEADC10C.
//
// 8000 - DFFF  a block outside behind the filter of the core: add_* is its register port on clk (write and read strobes, data four clocks after
//   add_rd_en), add_irq its interrupt, fir_* the stream it works on, see broadcast_core, m_* its way into memory (HP1, AXI3 on clk, 64 bits, writes only).
//   Without such a block tie its inputs to 0.
//
// clk: clock of the core, from the converter clock. The buses and the control pins run on a clock of the processor, FCLK0, that has to work before the converter clock
// can be set up. The pins of the processor itself are not in the RTL; its set-up (memory, FCLK0, UART1 over EMIO, HP0 with 64 bits) is software.
module rx_node_shell #(
    parameter [31:0] ID  = 32'd0,
    parameter [7:0] HAS  = 8'hFF,
    parameter N_ANT      = 3,
    parameter N_LE       = 5,
    parameter LO_PERIOD  = 20,
    parameter DOWN       = 5,
    parameter N_DDC      = 75,
    parameter PAR_DDC    = 5,
    parameter UP2        = 1,
    parameter DOWN2      = 1,
    parameter N_DDC2     = 95,
    parameter PAR_DDC2   = 5,
    parameter EXT_MEM    = 0,
    parameter N_TAPS     = 80,
    parameter PAR_FIR    = 5,
    parameter L_BLK      = 65536,
    parameter SOLVER     = 1,
    parameter PAR_SOLVE  = 1,
    parameter LATTICE    = 0,
    parameter FOLD       = 0,
    parameter MUL3       = 0,
    parameter FIR_EARLY  = 0,
    parameter FIR_WAIT   = 0,
    parameter RAMP_F     = 0,
    parameter RAMP_STEP  = 16,
    parameter L_SUM      = 80000,
    parameter PAR_NULL   = (N_ANT > 3) ? 4 : 2,
    parameter BYPASS_BF  = 0,
    parameter REC_AW     = 12,
    parameter OF_UP      = 32,
    parameter OF_DOWN    = 35,
    parameter OF_TAPS    = 895,
    parameter OF_PAR     = 2,
    parameter LOG2_N     = 13,
    parameter T2         = 0,
    parameter T2_COPY    = (LOG2_N < 15),
    parameter T2_GUARD   = 64,
    parameter LAG        = (1 << LOG2_N) / OF_UP * OF_DOWN,
    parameter SYM_LEN    = LAG / 8 * 9,
    parameter BIN        = 32
) (
    input  wire        adc_clk,
    input  wire [14*N_ANT-1:0] adc,
    input  wire        clk,
    input  wire        clk_ok,
    output wire        clk_reset,
    output wire [5*N_ANT-1:0] adc_delay,
    output wire        rf_sck,
    output wire        rf_sdi,
    input  wire        rf_sdo,
    output wire        rf_latch,
    output wire        rf_oe_n,
    output wire [N_LE:1] le,
    input  wire [N_LE:1] lock,
    output wire [ 2:1] led,
    input  wire        usb_sck,
    input  wire        usb_cs_n,
    input  wire        usb_mosi,
    output wire        usb_miso,
    output wire        usb_tx,
    input  wire        usb_rx,
    input  wire        ext10m,
    input  wire        pps,
    output wire        core_rst,
    output wire        add_wr_en,
    output wire        add_rd_en,
    output wire [15:0] add_addr,
    output wire [31:0] add_wdata,
    input  wire [31:0] add_rdata,
    input  wire        add_irq,
    output wire        fir_on,
    output wire [31:0] fir_len,
    output wire        fir_moved,
    output wire        fir_take,
    output wire [31:0] fir_x,
    output wire        fir_valid,
    output wire [31:0] fir_e,
    output wire [15:0] fir_tag,
    output wire        fir_live,
    input  wire [31:0] m_awaddr,
    input  wire        m_awvalid,
    output wire        m_awready,
    input  wire [63:0] m_wdata,
    input  wire        m_wlast,
    input  wire        m_wvalid,
    output wire        m_wready,
    output wire [ 1:0] m_bresp,
    output wire        m_bvalid,
    input  wire        m_bready
);
    // --- processor system ---
    wire [3:0] fclk_raw, fclk_rstn;
    wire fclk;
    wire [31:0] gp_awaddr, gp_araddr, gp_wdata, gp_rdata;
    wire [11:0] gp_awid, gp_arid, gp_bid, gp_rid;
    wire [3:0] gp_arlen;
    wire [1:0] gp_bresp, gp_rresp;
    wire gp_awvalid, gp_awready, gp_wvalid, gp_wready, gp_wlast, gp_bvalid, gp_bready, gp_arvalid, gp_arready, gp_rvalid, gp_rready, gp_rlast;
    wire [31:0] hp_awaddr;
    wire [63:0] hp_wdata;
    wire [1:0] hp_bresp;
    wire hp_awvalid, hp_awready, hp_wvalid, hp_wready, hp_wlast, hp_bvalid, hp_bready;
    wire core_irq;
    BUFG u_fclk (.I(fclk_raw[0]), .O(fclk));
    PS7 u_ps (
        .FCLKCLK(fclk_raw), .FCLKRESETN(fclk_rstn), .FCLKCLKTRIGN(4'd0), .IRQF2P({19'd0, core_irq}),
        .EMIOUART1TX(usb_tx), .EMIOUART1RX(usb_rx), .EMIOUART1CTSN(1'b0), .EMIOUART1DCDN(1'b0), .EMIOUART1DSRN(1'b0), .EMIOUART1RIN(1'b1),
        .MAXIGP0ACLK(fclk), .MAXIGP0AWADDR(gp_awaddr), .MAXIGP0AWID(gp_awid), .MAXIGP0AWVALID(gp_awvalid), .MAXIGP0AWREADY(gp_awready),
        .MAXIGP0WDATA(gp_wdata), .MAXIGP0WLAST(gp_wlast), .MAXIGP0WVALID(gp_wvalid), .MAXIGP0WREADY(gp_wready), .MAXIGP0BID(gp_bid),
        .MAXIGP0BRESP(gp_bresp), .MAXIGP0BVALID(gp_bvalid), .MAXIGP0BREADY(gp_bready), .MAXIGP0ARADDR(gp_araddr), .MAXIGP0ARID(gp_arid),
        .MAXIGP0ARLEN(gp_arlen), .MAXIGP0ARVALID(gp_arvalid), .MAXIGP0ARREADY(gp_arready), .MAXIGP0RDATA(gp_rdata), .MAXIGP0RID(gp_rid),
        .MAXIGP0RRESP(gp_rresp), .MAXIGP0RLAST(gp_rlast), .MAXIGP0RVALID(gp_rvalid), .MAXIGP0RREADY(gp_rready),
        .SAXIHP0ACLK(fclk), .SAXIHP0AWADDR(hp_awaddr), .SAXIHP0AWID(6'd0), .SAXIHP0AWLEN(4'd15), .SAXIHP0AWSIZE(2'b11),
        .SAXIHP0AWBURST(2'b01), .SAXIHP0AWCACHE(4'b0011), .SAXIHP0AWPROT(3'b000), .SAXIHP0AWLOCK(2'b00), .SAXIHP0AWQOS(4'd0),
        .SAXIHP0AWVALID(hp_awvalid), .SAXIHP0AWREADY(hp_awready), .SAXIHP0WDATA(hp_wdata), .SAXIHP0WID(6'd0), .SAXIHP0WSTRB(8'hFF),
        .SAXIHP0WLAST(hp_wlast), .SAXIHP0WVALID(hp_wvalid), .SAXIHP0WREADY(hp_wready), .SAXIHP0WRISSUECAP1EN(1'b0), .SAXIHP0BRESP(hp_bresp),
        .SAXIHP0BVALID(hp_bvalid), .SAXIHP0BREADY(hp_bready), .SAXIHP0ARVALID(1'b0), .SAXIHP0RREADY(1'b0), .SAXIHP0RDISSUECAP1EN(1'b0),
        .SAXIHP1ACLK(clk), .SAXIHP1AWADDR(m_awaddr), .SAXIHP1AWID(6'd0), .SAXIHP1AWLEN(4'd15), .SAXIHP1AWSIZE(2'b11),
        .SAXIHP1AWBURST(2'b01), .SAXIHP1AWCACHE(4'b0011), .SAXIHP1AWPROT(3'b000), .SAXIHP1AWLOCK(2'b00), .SAXIHP1AWQOS(4'd0),
        .SAXIHP1AWVALID(m_awvalid), .SAXIHP1AWREADY(m_awready), .SAXIHP1WDATA(m_wdata), .SAXIHP1WID(6'd0), .SAXIHP1WSTRB(8'hFF),
        .SAXIHP1WLAST(m_wlast), .SAXIHP1WVALID(m_wvalid), .SAXIHP1WREADY(m_wready), .SAXIHP1WRISSUECAP1EN(1'b0), .SAXIHP1BRESP(m_bresp),
        .SAXIHP1BVALID(m_bvalid), .SAXIHP1BREADY(m_bready), .SAXIHP1ARVALID(1'b0), .SAXIHP1RREADY(1'b0), .SAXIHP1RDISSUECAP1EN(1'b0)
    );
    (* ASYNC_REG = "TRUE" *) reg [1:0] rst_f;
    initial rst_f = 2'b11;
    always @(posedge fclk) rst_f <= {rst_f[0], ~fclk_rstn[0]};
    wire rst = rst_f[1];

    // --- two masters, one register bus: the one that asks first is served first ---
    wire p_req, p_we, u_req, u_we;
    wire [15:0] p_addr, u_addr;
    wire [31:0] p_wdata, u_wdata, answer;
    wire done;
    reg p_wait, u_wait, busy, usb;
    axi3_slave #(.AW(16)) u_axi (
        .clk(fclk), .rst(rst), .s_awid(gp_awid), .s_awaddr(gp_awaddr[15:0]), .s_awvalid(gp_awvalid), .s_awready(gp_awready), .s_wdata(gp_wdata),
        .s_wlast(gp_wlast), .s_wvalid(gp_wvalid), .s_wready(gp_wready), .s_bid(gp_bid), .s_bresp(gp_bresp), .s_bvalid(gp_bvalid),
        .s_bready(gp_bready), .s_arid(gp_arid), .s_araddr(gp_araddr[15:0]), .s_arlen(gp_arlen), .s_arvalid(gp_arvalid),
        .s_arready(gp_arready), .s_rid(gp_rid), .s_rdata(gp_rdata), .s_rresp(gp_rresp), .s_rlast(gp_rlast), .s_rvalid(gp_rvalid),
        .s_rready(gp_rready), .req(p_req), .we(p_we), .addr(p_addr), .wdata(p_wdata), .ack(done & ~usb), .rdata(answer)
    );
    spi_slave u_usb (
        .clk(fclk), .rst(rst), .spi_sck(usb_sck), .spi_cs_n(usb_cs_n), .spi_mosi(usb_mosi), .spi_miso(usb_miso), .req(u_req), .we(u_we),
        .addr(u_addr), .wdata(u_wdata), .ack(done & usb), .rdata(answer)
    );
    wire p_now = p_req | p_wait;
    wire u_now = u_req | u_wait;
    reg req;
    wire we = usb ? u_we : p_we;
    wire [15:0] addr = usb ? u_addr : p_addr;
    wire [31:0] wdata = usb ? u_wdata : p_wdata;
    always @(posedge fclk) begin
        req <= 1'b0;
        if (rst) {p_wait, u_wait, busy, usb} <= 4'd0;
        else begin
            p_wait <= p_now & (busy | u_now);
            u_wait <= u_now & busy;
            if (~busy & (p_now | u_now)) begin
                req  <= 1'b1;
                usb  <= u_now;
                busy <= 1'b1;
            end else if (done) busy <= 1'b0;
        end
    end

    // --- registers of the shell ---
    wire own = (addr[15:12] == 4'hE);
    reg own_done;
    reg [31:0] own_q;
    reg clk_off, ring_on;
    reg [15:0] pins;
    reg [19:0] delays;
    reg [31:0] ring_base;
    reg [4:0] ring_size;
    wire [31:0] ring_bytes;
    wire ring_bad;
    (* ASYNC_REG = "TRUE" *) reg [N_LE+1:0] in_1, in_2;
    always @(posedge fclk) begin
        in_1     <= {lock, rf_sdo, clk_ok};
        in_2     <= in_1;
        own_done <= req & own & ~rst;
        if (rst) begin
            clk_off   <= 1'b1;
            ring_on   <= 1'b0;
            pins      <= 16'h0008;
            delays    <= 20'd0;
            ring_base <= 32'd0;
            ring_size <= 5'd0;
        end else if (req & own & we)
            case (addr[5:2])
                4'h2: clk_off <= wdata[0];
                4'h3: pins <= wdata[15:0];
                4'h4: delays <= wdata[19:0];
                4'h5: ring_base <= wdata;
                4'h6: ring_size <= wdata[4:0];
                4'h7: ring_on <= wdata[0];
                default: ;
            endcase
        case (addr[5:2])
            4'h0: own_q <= ID;
            4'h1: own_q <= {in_2[N_LE+1:2], 6'd0, in_2[1:0]};
            4'h2: own_q <= {31'd0, clk_off};
            4'h3: own_q <= {16'd0, pins};
            4'h4: own_q <= {12'd0, delays};
            4'h5: own_q <= ring_base;
            4'h6: own_q <= {27'd0, ring_size};
            4'h7: own_q <= {31'd0, ring_on};
            4'h8: own_q <= ring_bytes;
            4'h9: own_q <= {31'd0, ring_bad};
            default: own_q <= 32'd0;
        endcase
    end
    assign clk_reset = clk_off;
    assign adc_delay = delays[5*N_ANT-1:0];
    assign le        = pins[8+:N_LE];
    assign {led, rf_oe_n, rf_latch, rf_sdi, rf_sck} = pins[5:0];

    // --- clock of the core ---
    (* ASYNC_REG = "TRUE" *) reg [2:0] rst_c;
    initial rst_c = 3'b111;
    always @(posedge clk or negedge clk_ok)
        if (!clk_ok) rst_c <= 3'b111;
        else rst_c <= {rst_c[1:0], 1'b0};
    // the FIFO of the converter words has caught up after 256 clocks
    reg [8:0] settle;
    assign core_rst = ~settle[8];
    initial settle = 9'd0;
    always @(posedge clk)
        if (rst_c[2]) settle <= 9'd0;
        else if (~settle[8]) settle <= settle + 1'b1;
    wire core_done, c_we, c_re;
    wire [15:0] c_addr;
    wire [31:0] c_wdata, c_q, core_answer;
    wire is_time = (c_addr[15:12] == 4'hF);
    wire is_add  = c_addr[15] & ~is_time;
    wire is_core = ~c_addr[15];
    reg [31:0] time_q;
    reg_port #(.AW(16), .RD_LAT(4), .CDC(1)) u_port (
        .clk(fclk), .rst(rst), .req(req & ~own), .we(we), .addr(addr), .wdata(wdata), .ack(core_done), .rdata(core_answer), .core_clk(clk),
        .ready(~core_rst), .wr_en(c_we), .rd_en(c_re), .core_addr(c_addr), .core_wdata(c_wdata), .core_rdata(is_time ? time_q : is_add ? add_rdata : c_q)
    );
    assign done   = own_done | core_done;
    assign answer = own_done ? own_q : core_answer;

    wire [31:0] pps_t, ref_t;
    wire [15:0] pps_n, ref_n;
    always @(posedge clk) time_q <= (c_addr[3:2] == 2'd0) ? pps_t : (c_addr[3:2] == 2'd1) ? ref_t : {pps_n, ref_n};
    freq_meter u_time (
        .clk(clk), .rst(core_rst), .ref_10m(ext10m), .pps(pps), .pps_t(pps_t), .ref_t(ref_t), .pps_count(pps_n), .ref_count(ref_n)
    );

    wire a_vld, a_lost;
    wire [14*N_ANT-1:0] a_word;
    cdc_fifo_lossy #(.W(14 * N_ANT)) u_adc (.wclk(adc_clk), .wdata(adc), .rclk(clk), .rvalid(a_vld), .rdata(a_word), .lost(a_lost));

    assign add_wr_en = c_we & is_add;
    assign add_rd_en = c_re & is_add;
    assign add_addr  = c_addr;
    assign add_wdata = c_wdata;

    wire irq_c, r_vld, r_rdy;
    wire [31:0] r_word;
    broadcast_core #(
        .HAS(HAS), .N_ANT(N_ANT), .LO_PERIOD(LO_PERIOD), .DOWN(DOWN), .N_DDC(N_DDC), .PAR_DDC(PAR_DDC), .UP2(UP2), .DOWN2(DOWN2), .N_DDC2(N_DDC2),
        .PAR_DDC2(PAR_DDC2), .EXT_MEM(EXT_MEM), .N_TAPS(N_TAPS), .PAR_FIR(PAR_FIR), .L_BLK(L_BLK), .SOLVER(SOLVER), .PAR_SOLVE(PAR_SOLVE), .LATTICE(LATTICE), .MUL3(MUL3), .FOLD(FOLD),
        .FIR_EARLY(FIR_EARLY), .FIR_WAIT(FIR_WAIT), .RAMP_F(RAMP_F), .RAMP_STEP(RAMP_STEP), .L_SUM(L_SUM), .PAR_NULL(PAR_NULL), .BYPASS_BF(BYPASS_BF), .REC_AW(REC_AW), .OF_UP(OF_UP),
        .OF_DOWN(OF_DOWN), .OF_TAPS(OF_TAPS), .OF_PAR(OF_PAR), .LAG(LAG), .SYM_LEN(SYM_LEN), .BIN(BIN), .LOG2_N(LOG2_N), .T2(T2), .T2_COPY(T2_COPY), .T2_GUARD(T2_GUARD)
    ) u_core (
        .clk(clk), .rst(core_rst), .wr_en(c_we & is_core), .wr_addr(c_addr), .wr_data(c_wdata), .rd_en(c_re & is_core), .rd_addr(c_addr),
        .rd_data(c_q), .irq(irq_c), .in_valid(a_vld), .in_lost(a_lost), .in_adc(a_word), .rec_clk(fclk), .rec_valid(r_vld),
        .rec_ready(r_rdy), .rec_data(r_word), .fir_on(fir_on), .fir_len(fir_len), .fir_moved(fir_moved), .fir_take(fir_take), .fir_x(fir_x),
        .fir_valid(fir_valid), .fir_e(fir_e), .fir_tag(fir_tag), .fir_live(fir_live), .ext_we(), .ext_waddr(), .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(32'd0)
    );
    (* ASYNC_REG = "TRUE" *) reg [1:0] irq_f;
    always @(posedge fclk) irq_f <= {irq_f[0], irq_c | add_irq};
    assign core_irq = irq_f[1];

    axi_ring_writer u_ring (
        .clk(fclk), .rst(rst), .on(ring_on), .base(ring_base), .size(ring_size), .written(ring_bytes), .failed(ring_bad), .in_valid(r_vld),
        .in_ready(r_rdy), .in_data(r_word), .m_awaddr(hp_awaddr), .m_awvalid(hp_awvalid), .m_awready(hp_awready), .m_wdata(hp_wdata),
        .m_wlast(hp_wlast), .m_wvalid(hp_wvalid), .m_wready(hp_wready), .m_bresp(hp_bresp), .m_bvalid(hp_bvalid), .m_bready(hp_bready)
    );
endmodule
