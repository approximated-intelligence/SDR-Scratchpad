`default_nettype none
// delay_line: q is d delayed by D enabled samples, registered (D = 0: a plain register). Contents start at zero.
module delay_line #(
    parameter W = 32,
    parameter D = 0
) (
    input  wire         clk,
    input  wire         en,
    input  wire [W-1:0] d,
    output wire [W-1:0] q
);
    generate
        if (D == 0) begin : direct
            reg [W-1:0] v;
            initial v = {W{1'b0}};
            always @(posedge clk) if (en) v <= d;
            assign q = v;
        end else begin : ring
            localparam AW = (D > 1) ? $clog2(D) : 1;
            reg [AW-1:0] a;
            initial a = {AW{1'b0}};
            always @(posedge clk) if (en) a <= (a == D - 1) ? {AW{1'b0}} : a + 1'b1;
            ram_sdp #(.W(W), .DEPTH(D), .AW(AW)) u_ram (
                .clk(clk), .we(en), .waddr(a), .wdata(d), .re(en), .raddr(a), .rdata(q)
            );
        end
    endgenerate
endmodule
