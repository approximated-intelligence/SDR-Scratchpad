"""Talks to hf_core and broadcast_core through their registers, the way the processor does."""

from pathlib import Path

import numpy as np
from rtl_bench import run_text

HF_BENCH = """`timescale 1ns/1ps
module tb;
    reg clk = 0, rst = 1; always #5 clk = ~clk;
    reg [49:0] op[0:%d]; reg [49:0] o = 0;
    integer n, f, k;
    reg we = 0, re = 0, sv = 0; reg [15:0] a = 0; reg [31:0] d = 0; wire [31:0] q; wire irq, txv; wire [15:0] ti, tq;
    hf_core #(%s) dut (.clk(clk), .rst(rst), .wr_en(we), .wr_addr(a), .wr_data(d), .rd_en(re), .rd_addr(a), .rd_data(q), .irq(irq),
        .in_valid(sv), .in_re(d[31:16]), .in_im(d[15:0]), .tx_valid(1'b0), .tx_re(16'd0), .tx_im(16'd0), .tx_out_valid(txv),
        .tx_rf_re(ti), .tx_rf_im(tq), .tx_polar_env(), .tx_polar_phase());
    initial begin
        $readmemh("%s", op); f = $fopen("%s");
        repeat (4) @(posedge clk); #1 rst = 0;
        for (n = 0; n <= %d; n = n + 1) begin
            o = op[n]; a = o[47:32]; d = o[31:0];
            case (o[49:48])
                0: begin we = 1; @(posedge clk); #1 we = 0; end
                1: begin re = 1; @(posedge clk); #1 re = 0; repeat (4) @(posedge clk); #1 $fdisplay(f, "%%0d", q); end
                2: begin
                    q_wait = 1;
                    while (q_wait) begin a = 16'h1000; re = 1; @(posedge clk); #1 re = 0; repeat (2) @(posedge clk); #1 q_wait = (q & d) != 0; end
                end
                default: begin sv = 1; @(posedge clk); #1 sv = 0; repeat (o[47:32]) @(posedge clk); #1; end
            endcase
        end
        $finish;
    end
    reg q_wait;
endmodule
"""

BROADCAST_BENCH = """`timescale 1ns/1ps
module tb;
    reg clk = 0, rst = 1; always #5 clk = ~clk;
    reg [49:0] op[0:%d]; reg [49:0] o = 0;
    reg [41:0] air[0:`SAMPLES]; reg [41:0] adc = 0; integer at = 0, t = 0; reg on = 0, iv = 0;
    integer n, f, r;
    reg we = 0, re = 0, q_wait; reg [15:0] a = 0; reg [31:0] d = 0; wire [31:0] q, w; wire irq, wv;
    broadcast_core #(%s) dut (.clk(clk), .rst(rst), .wr_en(we), .wr_addr(a), .wr_data(d), .rd_en(re), .rd_addr(a), .rd_data(q), .irq(irq),
        .in_valid(iv), .in_lost(1'b0), .in_adc(adc), .rec_clk(clk), .rec_valid(wv), .rec_ready(1'b1), .rec_data(w), .ext_we(), .ext_waddr(),
        .ext_wdata(), .ext_re(), .ext_raddr(), .ext_rdata(32'd0));
    always @(posedge clk) if (wv) $fdisplay(r, "%%0d", w);
    // 5 samples in 16 clocks
    always @(posedge clk) begin
        #1 t = (t == 15) ? 0 : t + 1; iv = 0;
        if (on && t %% 3 == 0 && t < 15 && at <= `SAMPLES) begin iv = 1; adc = air[at]; at = at + 1; end
    end
    initial begin
        $readmemh("%s", op); $readmemh(`AIR, air); f = $fopen("%s"); r = $fopen(`RECORD);
        repeat (4) @(posedge clk); #1 rst = 0;
        for (n = 0; n <= %d; n = n + 1) begin
            o = op[n]; a = o[47:32]; d = o[31:0];
            case (o[49:48])
                0: begin we = 1; @(posedge clk); #1 we = 0; end
                1: begin re = 1; @(posedge clk); #1 re = 0; repeat (4) @(posedge clk); #1 $fdisplay(f, "%%0d", q); end
                2: begin
                    q_wait = 1;
                    while (q_wait) begin a = 16'h1000; re = 1; @(posedge clk); #1 re = 0; repeat (4) @(posedge clk); #1 q_wait = (q & d) == 0; end
                end
                default: begin on = 1; while (at < d) @(posedge clk); #1; end
            endcase
        end
        $finish;
    end
endmodule
"""


class Bus:
    """Collects accesses; run() returns the words of all reads."""

    def __init__(self) -> None:
        self.ops: list[int] = []

    def put(self, *, address: int, value: int) -> None:
        self.ops.append(address << 32 | (int(value) & 0xFFFFFFFF))

    def get(self, *, address: int, count: int = 1, step: int = 4) -> None:
        self.ops += [1 << 48 | (address + step * i) << 32 for i in range(count)]

    def wait(self, *, mask: int = 0xFFFFFFFF) -> None:
        self.ops.append(2 << 48 | mask)

    def sample(self, *, value: complex, clocks: int) -> None:
        word = (int(value.real) & 0xFFFF) << 16 | int(value.imag) & 0xFFFF
        self.ops.append(3 << 48 | clocks << 32 | word)

    def table(self, *, address: int, words: list[int]) -> None:
        self.put(address=0x10, value=0)
        for w in words:
            self.put(address=address, value=w)

    def until(self, *, sample: int) -> None:
        """broadcast_core only: starts the converter samples and waits for one of them."""
        self.ops.append(3 << 48 | sample)

    def run(
        self,
        *,
        tmp: Path,
        params: dict[str, int] | None = None,
        adc: np.ndarray | None = None,
    ) -> np.ndarray:
        (tmp / "ops.hex").write_text(
            "\n".join(f"{o:x}" for o in self.ops) + "\n", encoding="utf-8"
        )
        values = ", ".join(f".{k}({v})" for k, v in (params or {}).items())
        last = len(self.ops) - 1
        bench = HF_BENCH
        if adc is not None:
            words = [
                int(c) & 0x3FFF | (int(b) & 0x3FFF) << 14 | (int(a) & 0x3FFF) << 28
                for c, b, a in adc
            ]
            (tmp / "air.hex").write_text(
                "\n".join(f"{w:x}" for w in words) + "\n", encoding="utf-8"
            )
            names = {
                "SAMPLES": len(words) - 1,
                "AIR": f'"{tmp / "air.hex"}"',
                "RECORD": f'"{tmp / "record.txt"}"',
            }
            bench = (
                "".join(f"`define {k} {v}\n" for k, v in names.items())
                + BROADCAST_BENCH
            )
        run_text(
            tmp=tmp,
            bench=bench % (last, values, tmp / "ops.hex", tmp / "words.txt", last),
        )
        text = (tmp / "words.txt").read_text(encoding="utf-8")
        return np.array([int(w) for w in text.split()], dtype=np.int64)


def recorded(*, tmp: Path) -> np.ndarray:
    """All words of the recorder; none may be marked as a gap."""
    words = np.array(
        [int(w) for w in (tmp / "record.txt").read_text(encoding="utf-8").split()],
        dtype=np.int64,
    )
    assert not (words >> 30).any()
    return words


def pairs(words: np.ndarray) -> np.ndarray:
    """Recorder words as complex numbers in the 16-bit scale."""
    return (
        (words >> 15 ^ 0x4000) - 0x4000 + 1j * ((words & 0x7FFF ^ 0x4000) - 0x4000)
    ) * 2
