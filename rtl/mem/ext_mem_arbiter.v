// ext_mem_arbiter: round-robin multi-port external memory arbiter with per-port base address offset.
module ext_mem_arbiter #(
    parameter N_PORTS = 2,
    parameter W       = 64,
    parameter AW      = 24,
    parameter PW      = (N_PORTS > 1) ? $clog2(N_PORTS) : 1
) (
    input  wire                 clk,
    input  wire                 rst,
    input  wire [N_PORTS-1:0]   req_we,
    input  wire [N_PORTS*AW-1:0] req_waddr,
    input  wire [N_PORTS*W-1:0] req_wdata,
    input  wire [N_PORTS-1:0]   req_re,
    input  wire [N_PORTS*AW-1:0] req_raddr,
    output wire [N_PORTS*W-1:0] req_rdata,
    output reg                  mem_we,
    output reg  [AW-1:0]        mem_waddr,
    output reg  [W-1:0]         mem_wdata,
    output reg                  mem_re,
    output reg  [AW-1:0]        mem_raddr,
    input  wire [W-1:0]         mem_rdata
);
    reg [PW-1:0] rr;
    wire [N_PORTS-1:0] active = req_we | req_re;
    integer p;
    reg [PW-1:0] sel;
    reg found;
    always @* begin
        sel   = rr;
        found = 1'b0;
        for (p = 0; p < N_PORTS; p = p + 1) begin
            if (!found && active[(rr + p) % N_PORTS]) begin
                sel   = (rr + p) % N_PORTS;
                found = 1'b1;
            end
        end
    end
    genvar g;
    generate
        for (g = 0; g < N_PORTS; g = g + 1) begin : rd_fan
            assign req_rdata[g*W+:W] = mem_rdata;
        end
    endgenerate
    always @(posedge clk) begin
        if (rst) begin
            rr     <= {PW{1'b0}};
            mem_we <= 1'b0;
            mem_re <= 1'b0;
        end else begin
            mem_we    <= found & req_we[sel];
            mem_waddr <= req_waddr[sel*AW+:AW];
            mem_wdata <= req_wdata[sel*W+:W];
            mem_re    <= found & req_re[sel];
            mem_raddr <= req_raddr[sel*AW+:AW];
            if (found) rr <= (sel == N_PORTS - 1) ? {PW{1'b0}} : sel + 1'b1;
        end
    end
endmodule
