`default_nettype none
// reg_port: from the request and acknowledge of a bus slave to the register port of a core: strobes for one clock, read data a fixed number of
// clocks later. With CDC = 1 the core has a clock of its own.
//
// ready (clock of the core) low: the core has no clock or is in reset. Then a request is answered at once, reads give 32'hDEADC10C.
module reg_port #(
    parameter AW     = 16,
    parameter RD_LAT = 4,
    parameter CDC    = 0
) (
    input  wire          clk,
    input  wire          rst,
    input  wire          req,
    input  wire          we,
    input  wire [AW-1:0] addr,
    input  wire [  31:0] wdata,
    output reg           ack,
    output reg  [  31:0] rdata,
    input  wire          core_clk,
    input  wire          ready,
    output reg           wr_en,
    output reg           rd_en,
    output reg  [AW-1:0] core_addr,
    output reg  [  31:0] core_wdata,
    input  wire [  31:0] core_rdata
);
    reg call, busy;
    wire answer, up;
    reg answer_c;
    reg [RD_LAT:0] wt;
    reg [31:0] data_c;
    wire call_c;
    generate
        if (CDC != 0) begin : g_cdc
            (* ASYNC_REG = "TRUE" *) reg [1:0] s_call, s_answer, s_up;
            always @(posedge core_clk) s_call <= {s_call[0], call};
            always @(posedge clk) begin
                s_answer <= {s_answer[0], answer_c};
                s_up     <= {s_up[0], ready};
            end
            assign call_c = s_call[1];
            assign answer = s_answer[1];
            assign up     = s_up[1];
        end else begin : g_same
            assign call_c = call;
            assign answer = answer_c;
            assign up     = ready;
        end
    endgenerate

    // side of the bus: address and data stay until ack, so only call has to be synchronised
    always @(posedge clk) begin
        ack <= 1'b0;
        if (rst) begin
            call <= 1'b0;
            busy <= 1'b0;
        end else if (req & ~up) begin
            ack   <= 1'b1;
            rdata <= 32'hDEADC10C;
        end else if (req) begin
            call <= ~call;
            busy <= 1'b1;
        end else if (busy & (~up | answer == call)) begin
            busy  <= 1'b0;
            ack   <= 1'b1;
            rdata <= up ? data_c : 32'hDEADC10C;
        end
    end

    // side of the core
    reg seen;
    initial {call, busy, seen, answer_c} = 4'd0;
    always @(posedge core_clk) begin
        wr_en <= 1'b0;
        rd_en <= 1'b0;
        wt    <= {wt[RD_LAT-1:0], rd_en | wr_en};
        if (~ready) begin
            seen     <= call_c;
            answer_c <= call_c;
            wt       <= {(RD_LAT + 1) {1'b0}};
        end else begin
            if (seen != call_c && ~wr_en && ~rd_en && wt == 0) begin
                wr_en      <= we;
                rd_en      <= ~we;
                core_addr  <= addr;
                core_wdata <= wdata;
                seen       <= call_c;
            end
            if (wt[RD_LAT]) begin
                data_c   <= core_rdata;
                answer_c <= seen;
            end
        end
    end
endmodule
