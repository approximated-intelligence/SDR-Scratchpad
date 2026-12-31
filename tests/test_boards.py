"""The FPGA tops of the boards: from the converter pins to the memory of the processor, both register buses, the pin files."""

import re
import runpy
from pathlib import Path

import numpy as np
import pytest
from rtl_bench import ROOT, run_text
from rtl_bus import pairs
from test_broadcast_core import TAPS, gain

# SPI mode 0 master: 125 ns per bit, slower than a sixth of either clock
SPI = """
    reg sck = 0, cs_n = 1, mosi = 0; wire miso;
    reg [31:0] spi_in;
    task spi_bits(input [31:0] v, input integer n); integer b; begin
        for (b = n - 1; b >= 0; b = b - 1) begin
            mosi = v[b]; #SPI_HALF sck = 1; spi_in = {spi_in[30:0], miso}; #SPI_HALF sck = 0;
        end
    end endtask
    task spi_write(input [15:0] a, input [31:0] v); begin
        cs_n = 0; #SPI_HALF; spi_bits(8'h00, 8); spi_bits(a, 16); spi_bits(v, 32); #SPI_HALF cs_n = 1; #(6 * SPI_HALF);
    end endtask
    task spi_read(input [15:0] a, input keep, input integer n); integer w; begin
        cs_n = 0; #SPI_HALF; spi_bits({1'b1, keep, 6'd0}, 8); spi_bits(a, 16); spi_bits(0, 8);
        for (w = 0; w < n; w = w + 1) begin
            if (w > 0) spi_bits(0, 8);
            spi_bits(0, 32); $fdisplay(f, "%0d", spi_in);
        end
        #SPI_HALF cs_n = 1; #(6 * SPI_HALF);
    end endtask
"""

RECEIVER = """`timescale 1ns/1ps
module tb;
    localparam N = @N@; localparam real SPI_HALF = 62.5; integer f, n, i;
    initial f = $fopen("@OUT@");
@SPI@
    reg [14*N-1:0] air[0:@LAST@]; reg [14*N-1:0] word; integer at = 0; reg dco = 0, run = 0;
    reg ref10 = 0, pps = 0; reg [5:1] lock = 5'b10110; wire [5:1] le; wire [2:1] led;
    wire rs, rd, rl, ro, txd; reg [31:0] v;
    always #50 ref10 = ~ref10;
@PINS@
    initial $readmemh("@AIR@", air);
    @TOP@ #(.N_ANT(N), .HAS(8'h80)) dut (@PORTS@, .rf_sdo(1'b1), .lock(lock), .usb_sck(sck), .usb_cs_n(cs_n),
        .usb_mosi(mosi), .usb_miso(miso), .usb_tx(txd), .usb_rx(1'b1), .ext10m(ref10), .pps(pps), .rf_sck(rs), .rf_sdi(rd), .rf_latch(rl),
        .rf_oe_n(ro), .le(le), .led(led));
    task put(input [15:0] a, input [31:0] v); dut.u_shell.u_ps.write({16'h4000, a}, v); endtask
    task get(input [15:0] a, input integer n); integer i; begin
        dut.u_shell.u_ps.read({16'h4000, a}, n);
        for (i = 0; i < n; i = i + 1) $fdisplay(f, "%0d", dut.u_shell.u_ps.got[i]);
    end endtask
    reg [47:0] op[0:@OPS@];
    initial begin
        $readmemh("@OPFILE@", op);
        #1000;
        // without converter clock: the shell answers, the core says that it cannot
        get(16'hE000, 2); get(16'h0000, 1);
        put(16'hE00C, 32'h1533); #100 $fdisplay(f, "%0d", {le, led, ro, rl, rd, rs});
        put(16'hE008, 0); run = 1; #3000;
        get(16'hE004, 1); get(16'h0000, 1);
        // the same registers over SPI, also while the processor reads
        spi_read(16'hE000, 0, 2); spi_write(16'h001C, 0); spi_read(16'h0000, 0, 2);
        fork
            begin spi_write(16'h0154, 32'h12345678); spi_read(16'h0154, 1, 2); end
            for (i = 0; i < 40; i = i + 1) begin dut.u_shell.u_ps.read(32'h40000000, 1); if (dut.u_shell.u_ps.got[0] != 32'h42434D44) $display("FAIL bus"); end
        join
        put(16'hE010, 32'h@DELAY@);
        for (n = 0; n <= @OPS@; n = n + 1) put(op[n][47:32], op[n][31:0]);
        put(16'hE014, 32'h00100000); put(16'hE018, 1); put(16'hE01C, 1);
        pps = 1; #200 pps = 0; #@TIME@ pps = 1; #200 pps = 0;
        put(16'h0014, 1); #3000;
        get(16'hF000, 3); get(16'hE020, 2); get(16'h0008, 1);
        for (i = 0; i < 1024; i = i + 1) begin
            $fdisplay(f, "%0d", dut.u_shell.u_ps.mem[i][31:0]); $fdisplay(f, "%0d", dut.u_shell.u_ps.mem[i][63:32]);
        end
        $finish;
    end
endmodule
"""
CMOS = """
    // the word changes with the falling edge
    always #10 if (run) begin dco = ~dco; if (!dco) begin word = air[at]; at = (at == @LAST@) ? 0 : at + 1; end end"""
LVDS = """
    // even bits around the falling edge, the odd bits of the same sample around the next rising one, 1.5 ns before the edge to 2.5 ns after it
    reg [7*N-1:0] q = 0, p = 0; wire [7*N-1:0] m = ~p; integer b;
    always begin
        if (!run) #1; else begin
            word = air[at]; at = (at == @LAST@) ? 0 : at + 1;
            for (b = 0; b < 7 * N; b = b + 1) q[b] = word[2*b];
            p = q;
            #1.5 dco = 0; #2.5;
            for (b = 0; b < 7 * N; b = b + 1) q[b] = word[2*b+1];
            p = q;
            #1.5 dco = 1; #2.5;
        end
    end"""


@pytest.mark.parametrize("antennas", [3, 4])
@pytest.mark.parametrize("board", ["digital", "if_fdm"])
def test_receiver_from_pins_to_memory(
    tmp_path: Path, board: str, antennas: int
) -> None:
    fast = board == "if_fdm"
    amp = np.array([1.0, 0.6 * np.exp(0.7j), 0.8 * np.exp(-1.9j), 0.5 * np.exp(2.5j)])[
        :antennas
    ]
    period = 25 if fast else 5
    t = np.arange(5000)
    # 0.3 MHz above the frequency of the tuner
    tone = 0.2 + 0.3 / (125 if fast else 50)
    air = np.rint(6000 * np.real(amp * np.exp(2j * np.pi * t * tone)[:, None])).astype(
        int
    )
    ops: list[tuple[int, int]] = []

    def table(address: int, words: list[int]) -> None:
        ops.append((0x10, 0))
        ops.extend((address, w) for w in words)

    turn = np.exp(-2j * np.pi * np.arange(period) * 0.2) * 32767
    table(0x40, [(round(z.imag) & 0xFFFF) << 16 | round(z.real) & 0xFFFF for z in turn])
    if fast:
        first = np.rint(
            2**17 * np.sinc((np.arange(19) - 9) / 5) * np.kaiser(19, 6) / 5
        ).astype(int)
        n = np.arange(75) - 37
        second = np.rint(2**17 * np.sinc(n / 5.6) * np.kaiser(75, 7) / 5.6 * 2).astype(
            int
        )
        table(0x44, [int(c) for c in first])
        table(0x48, [*(int(c) for c in second), 0])
        ops.append((0x54, gain(mult=65536, shift=16)))
    else:
        table(0x44, [int(c) for c in TAPS])
    ops += [
        (0x50, gain(mult=65536, shift=15)),
        (0x58, period),
        (0x18, 2),
        (0x14, 0b100001),
    ]
    (tmp_path / "ops.hex").write_text(
        "\n".join(f"{a << 32 | v & 0xFFFFFFFF:x}" for a, v in ops) + "\n"
    )
    lines = [sum((int(v) & 0x3FFF) << 14 * i for i, v in enumerate(row)) for row in air]
    (tmp_path / "air.hex").write_text("\n".join(f"{w:x}" for w in lines) + "\n")
    ports = (
        ".d_p(p), .d_m(m), .adc1_dco_p(dco), .adc1_dco_m(~dco)"
        if fast
        else ".d(word), .dco1(dco)"
    )
    text = RECEIVER.replace("@PINS@", LVDS if fast else CMOS).replace("@SPI@", SPI)
    fill = {
        "N": antennas,
        "OUT": tmp_path / "out.txt",
        "LAST": len(air) - 1,
        "AIR": tmp_path / "air.hex",
        "OPS": len(ops) - 1,
        "OPFILE": tmp_path / "ops.hex",
        "TOP": f"rx_node_{board}_top",
        "PORTS": ports,
        "DELAY": "21084",  # 4 taps for every converter
        "TIME": 100000,
    }
    for key, value in fill.items():
        text = text.replace(f"@{key}@", str(value))
    extra = [
        "board/rx_node_shell.v",
        f"board/rx_node_{board}_top.v",
        "tb/xilinx_models.v",
    ]
    assert "FAIL" not in run_text(tmp=tmp_path, bench=text, extra=extra)
    got = [int(w) for w in (tmp_path / "out.txt").read_text().split()]
    name = (0x49464430 if fast else 0x44494730) + antennas
    assert got[:3] == [name, 0b10110 << 8 | 2, 0xDEADC10C]
    # LE 1, 3, 5, LED 1 2, OE_N 0, LATCH 0, SDI, SCK
    assert got[3] == 0b10101_11_0_0_1_1
    assert got[4:6] == [0b10110 << 8 | 3, 0x42434D44]
    assert got[6:8] == [name, 0b10110 << 8 | 3]
    assert got[8:10] == [0x42434D44, 0x80]
    assert got[10:12] == [0x12345678] * 2
    pps_t, _, counts, written, failed, errors = got[12:18]
    assert counts >> 16 == 2
    assert pps_t > 100000 * 0.16
    # 10 MS/s, one word per antenna, 100 us; the ring has 8 KiB
    assert abs(written / (4 * antennas * 1000) - 1) < 0.05
    assert failed == errors == 0
    words = np.array(got[18:], dtype=np.int64)
    assert not (words >> 30).any()
    # the newest words overwrite the oldest ones, so the ring is read from there on
    start = written % 8192 // 4
    skip = -(written // 4 - 2048) % antennas
    z = pairs(np.roll(words, -start))[skip:]
    z = z[: len(z) // antennas * antennas].reshape(-1, antennas)
    assert abs(z / z[:, :1] - amp / amp[0]).max() < 0.02
    assert abs(np.abs(z[:, 0]) / 24000 - 1).max() < 0.05
    turn = np.angle(z[1:, 0] / z[:-1, 0]) / 2 / np.pi
    assert abs(turn - 0.03).max() < 0.002


TRANSCEIVER = """`timescale 1ns/1ps
module tb;
    localparam real SPI_HALF = 130; integer f, n;
    initial f = $fopen("@OUT@");
@SPI@
    reg clk = 0; always #20.345 clk = ~clk;
    wire irq, scki, bck, lrck; reg dout = 0; reg [31:0] pair = 0; integer t = 0, b = 0; reg old = 0;
    // converter: the upper bit one bit clock after the edge of the channel clock, 24 bits
    reg saw = 0; always @(posedge bck) saw <= lrck;
    always @(negedge bck) begin
        b = (saw != old) ? 0 : b + 1; old = saw;
        if (b == 0 && !lrck) begin t = t + 1; pair = {16'd0, 16'd0}; pair[31:16] = $rtoi(8000 * $cos(t * @TURN@)); pair[15:0] = $rtoi(8000 * $sin(t * @TURN@)); end
        #30 dout = (b >= 0 && b < 16) ? (lrck ? pair[15-b] : pair[31-b]) : 1'b1;
    end
    trx_v4_fpga_top dut (.clk(clk), .spi_sck(sck), .spi_cs_n(cs_n), .spi_mosi(mosi), .spi_miso(miso), .irq(irq), .i2s_scki(scki), .i2s_bck(bck),
        .i2s_lrck(lrck), .i2s_dout(dout));
    reg [47:0] op[0:@OPS@];
    initial begin
        $readmemh("@OPFILE@", op);
        #2000 spi_read(16'h0000, 0, 2); spi_write(16'h8000, 0);
        for (n = 0; n <= @OPS@; n = n + 1) spi_write(op[n][47:32], op[n][31:0]);
        #6000000;
        spi_write(16'h003C, 32'h3FF);
        spi_read(16'h1044, 1, 60);
        spi_read(16'h1040, 0, 1); spi_read(16'h1044, 1, 1);
        // Viterbi: the answers wait in a buffer behind one address
        spi_read(16'h104C, 1, @BITS@);
        $fdisplay(f, "%0d", irq);
        // waterfall: how many samples wait, then the first ones
        spi_read(16'h8000, 0, 1); spi_read(16'h7000, 0, 64);
        $finish;
    end
endmodule
"""


def test_transceiver_from_converter_to_spi(tmp_path: Path) -> None:
    taps = np.rint(
        2**17 * np.sinc((np.arange(111) - 55) / 11.2) * np.kaiser(111, 7) / 11.2
    )
    ops: list[tuple[int, int]] = [(0x10, 0)]
    # tuner to 6 kHz, the tone lies at 6.5 kHz
    turn = np.exp(-2j * np.pi * np.arange(16) / 16) * 32767
    ops += [
        (0x14, (round(z.imag) & 0xFFFF) << 16 | round(z.real) & 0xFFFF) for z in turn
    ]
    ops += [
        (0x10, 0),
        *((0x1C, int(c)) for c in taps),
        (0x08, gain(mult=65536, shift=16)),
        (0x0C, 16),
    ]
    rng = np.random.default_rng(1)
    bits = [*rng.integers(0, 2, 90).tolist(), 0, 0, 0, 0, 0, 0]
    ops.append((0x64, 0x5B << 7 | 0x79))
    state = 0
    for bit in bits:
        state = state << 1 & 0x7F | bit
        coded = [(state & p).bit_count() & 1 for p in (0x79, 0x5B)]
        ops.append((0x70, sum((9 if c else 7) << 4 * i for i, c in enumerate(coded))))
    ops.append((0x04, 1 << 11))
    (tmp_path / "ops.hex").write_text(
        "\n".join(f"{a << 32 | v & 0xFFFFFFFF:x}" for a, v in ops) + "\n"
    )
    text = TRANSCEIVER.replace("@SPI@", SPI)
    fill = {
        "OUT": tmp_path / "out.txt",
        "TURN": 2 * np.pi * 6500 / 96000,
        "OPS": len(ops) - 1,
        "OPFILE": tmp_path / "ops.hex",
        "BITS": len(bits) + 1,
    }
    for key, value in fill.items():
        text = text.replace(f"@{key}@", str(value))
    run_text(tmp=tmp_path, bench=text, extra=["board/trx_v4_fpga_top.v"])
    got = np.array(
        [int(w) for w in (tmp_path / "out.txt").read_text().split()], dtype=np.int64
    )
    # the samples from before the tuner
    got, count, snap = got[:-65], got[-65], got[-64:]
    x = ((snap >> 16 ^ 0x8000) - 0x8000) + 1j * ((snap & 0xFFFF ^ 0x8000) - 0x8000)
    assert count == 1024
    assert abs(np.abs(x) / 8000 - 1).max() < 0.01
    assert abs(np.angle(x[1:] / x[:-1]) / 2 / np.pi - 6500 / 96000).max() < 0.001
    assert got[:2].tolist() == [0x4846444D, 0x0091]
    # nothing is lost between the words of one transfer or between two transfers
    z = np.r_[got[2:62], got[63]][40:]
    assert got[62] >> 31 == 1
    z = ((z >> 16 ^ 0x8000) - 0x8000) + 1j * ((z & 0xFFFF ^ 0x8000) - 0x8000)
    assert abs(np.abs(z) / 8000 - 1).max() < 0.02
    assert abs(np.angle(z[1:] / z[:-1]) / 2 / np.pi - 500 / 9600).max() < 0.002
    word = got[64:-1]
    assert (word[:-1] >> 31 == 1).all()
    assert (word[:-1] & 1).tolist() == bits
    assert word[-1] >> 31 == 0
    assert got[-1] == 0


def test_pin_files_follow_the_boards() -> None:
    made = runpy.run_path(str(ROOT / "tools/gen_fpga_pins.py"))["files"]()
    assert {p.name for p in made} >= {
        "trx_v4_fpga.pcf",
        "rx_node_digital_3.xdc",
        "rx_node_if_fdm_3.xdc",
    }
    for path, text in made.items():
        assert path.exists() and path.read_text() == text, "run make rtl-pins"


@pytest.mark.parametrize(
    "pins",
    sorted(p.name for p in (ROOT / "rtl/board").iterdir() if p.suffix != ".v"),
)
def test_every_port_has_one_pin(pins: str) -> None:
    top = re.sub(r"(_\d)?\.\w+$", "_top.v", pins)
    antennas = int(pins[-5]) if pins.endswith("xdc") else 0
    text = (ROOT / "rtl/board" / pins).read_text()
    if pins.endswith("xdc"):
        found = re.findall(r"PACKAGE_PIN (\w+) .*\[get_ports \{(.*)\}\]", text)
        placed = [name for _, name in found]
        assert len({ball for ball, _ in found}) == len(found)
    else:
        placed = [
            line.split()[1] for line in text.splitlines() if line.startswith("set_io")
        ]
    size = {
        "14*N_ANT-1:0": range(14 * antennas),
        "7*N_ANT-1:0": range(7 * antennas),
        "N_LE:1": range(1, 6),
        "2:1": range(1, 3),
    }
    want = []
    header = (ROOT / "rtl/board" / top).read_text().split(");")[0]
    for _, width, name in re.findall(
        r"(input|output) +wire +(?:\[ *(.*?)\])? *(\w+)", header
    ):
        want += [f"{name}[{i}]" for i in size[width]] if width else [name]
    assert sorted(placed) == sorted(want)
