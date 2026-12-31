"""The setup program for DVB-T2: against the numbers of EN 302 755, a model of the registers, and dvbt2_remod with a real signal size."""

import shutil
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

import dvbt2_setup as t2
import numpy as np
import pytest
from rtl_bench import run_text

CORDIC = 1.646760258
# data cells of an ordinary symbol, table 48 without tone reservation: 16K, 16K extended, 32K, 32K extended
CELLS = {
    1: (12418, 12678, None, None),
    2: (12436, 12698, 24886, 25412),
    3: (12988, 13262, None, None),
    4: (13002, 13276, 26022, 26572),
    5: (13272, 13552, None, None),
    6: (13288, 13568, 26592, 27152),
    7: (13416, 13698, 26836, 27404),
    8: (13406, 13688, 26812, 27376),
}
# 16K extended, guard interval 1/16, PP4, 64-QAM, five symbols in a frame
HALF, DX, DY, FRAME, FFT, GUARD = 6960, 12, 2, 5, 16384, 1024
K = np.arange(2 * HALF + 1)


def example() -> t2.Signal:
    return t2.signal(
        fft=16,
        extended=True,
        guard="1/16",
        pattern=4,
        qam=64,
        symbols=FRAME,
        reserved_tones=True,
    )


def transmitted(*, rng: np.random.Generator) -> np.ndarray:
    """Cells of one frame as the standard says, without the program under test but for its lists."""
    state, w = [1] * 11, []
    for _ in K:
        w.append(state[-1])
        state = [state[-1] ^ state[-3], *state[:-1]]
    sign = 1 - 2 * np.array(w)
    chips = [0, 1, 0, 0, 1]  # 4D
    level = np.arange(-7, 8, 2) / np.sqrt(42)
    cells = rng.choice(level, (FRAME, len(K))) + 1j * rng.choice(level, (FRAME, len(K)))
    sig = example()
    for n in range(FRAME):
        s = sign * (1 - 2 * chips[n])
        if n in (0, FRAME - 1):
            at = K % (3 if n == 0 else 12) == 0
            size = np.sqrt(31) / 5 if n == 0 else 7 / 4
            cells[n, at] = s[at] * size
            continue
        # tones: shifted by the place of the scattered pilots, 12 for the odd symbols, and 144 of the extended carriers modulo 24
        cells[n, np.array(sig.reserved) + 12 * (n % 2)] = 0.5
        cells[n, list(sig.continual)] = s[list(sig.continual)] * 8 / 3
        at = (K % 24 == 12 * (n % 2)) | (K == 0) | (K == K[-1])
        cells[n, at] = s[at] * 7 / 4
    return cells


def channel(*, delays: tuple[int, ...], sizes: tuple[complex, ...]) -> np.ndarray:
    turn = np.exp(-2j * np.pi * np.outer(K - HALF, delays) / FFT)
    return turn @ np.array(sizes)


# before the strongest path, and as late as the receiver allows
DELAYS = (0, 700, -200)
SIZES = (1, 0.4 * np.exp(2j), 0.2 * np.exp(-1j))


@pytest.mark.parametrize("pattern", range(1, 9))
def test_number_of_data_cells(pattern: int) -> None:
    for i, cells in enumerate(CELLS[pattern]):
        make = partial(
            t2.signal,
            fft=(16, 32)[i // 2],
            extended=bool(i % 2),
            guard="1/128",
            pattern=pattern,
            qam=256,
            symbols=60,
            reserved_tones=True,
        )
        if cells is None:
            with pytest.raises(ValueError, match="does not exist"):
                make()
            continue
        sig = make()
        for n in range(1, 1 + sig.dy):
            pilots = set(t2.row_carriers(sig=sig, number=n).tolist())
            pilots |= {0, sig.carriers - 1, *sig.continual}
            assert sig.carriers - len(pilots) == cells
            # as dvbt2_remod moves them
            shift = (sig.dx * (n % sig.dy) + sig.k_ext) % (sig.dx * sig.dy)
            tones = {k + shift for k in sig.reserved}
            assert not tones & pilots
            assert max(tones) < sig.carriers


def test_what_cannot_work_is_refused() -> None:
    good = partial(
        t2.signal,
        fft=32,
        extended=True,
        guard="1/16",
        pattern=4,
        qam=64,
        symbols=50,
    )
    good()
    for bad in (
        partial(good, rotated=True),
        partial(good, fft=8),
        partial(good, symbols=4000),
    ):
        with pytest.raises(ValueError, match=r"chip|only|symbols"):
            bad()


@dataclass(kw_only=True)
class Registers:
    """What the program sees of a receiver: time goes on with sleep, rows are pilots behind a channel."""

    offset: float
    noise: float = 0.0
    now: float = 0.0
    page: int = 0
    first: int = 0
    row_from: int = 0
    regs: dict[int, int] = field(default_factory=dict)
    eq: list[complex] = field(default_factory=list)
    symbol: int = FFT + GUARD
    frame: int = 2048 + FRAME * (FFT + GUARD)
    p1: int = 7777

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(3)
        self.cells = transmitted(rng=self.rng)
        self.h = channel(delays=DELAYS, sizes=SIZES) * 20000

    def sleep(self, seconds: float) -> None:
        self.now += seconds * t2.RATE

    def write(self, address: int, value: int) -> None:
        self.regs[address] = value
        if address == 0x10:
            self.eq = []
        elif address == 0xCC:
            a, b = (t2.signed(word=v, bits=18) for v in (self.regs[0x20], value))
            self.eq.append(complex(a, b))
        elif address == 0x1C and value & 16:
            self.first = self.regs[0xDC]
            assert (self.first - self.p1) % self.frame == 0
            assert self.first > self.now
        elif address == 0x1C and value & 64:
            self.row_from = max(self.last() + 2, 0)

    def last(self) -> int:
        """Number of the last symbol that is complete."""
        frames, rest = divmod(int(self.now) - self.first, self.frame)
        return frames * FRAME + min(rest // self.symbol, FRAME) - 1

    def turn(self, number: int) -> float:
        """Phase in the middle of a symbol."""
        at = number // FRAME * 2048 + number * self.symbol
        nco = t2.signed(word=self.regs.get(0xD8, 0), bits=32) / 2**32
        return (self.offset - nco) * at

    def read(self, address: int) -> int:
        p1 = np.exp(2j * np.pi * (1024 * (self.offset + 6e-7) + 542 / 1024)) * 1e6
        page = self.regs.get(0x1D0, 0) >> 8
        if address >= 0x6000:
            return self.word(place=page * 1024 + (address - 0x6000) // 8) >> (
                32 * (address >> 2 & 1)
            ) & (2**32 - 1)
        answers = {
            0x14: lambda: self.regs.get(0x14, 0),
            0x1000: lambda: 8 | (self.last() >= self.row_from) << 4,
            0x1008: lambda: int(self.now),
            0x100C: lambda: self.last() & 0xFFFF | (self.row_from & 0xFFFF) << 16,
            0x106C: lambda: self.last() % FRAME | self.row_from % FRAME << 16,
            0x1010: lambda: round(self.turn(self.last()) * 2**32) & (2**32 - 1),
            0x1060: lambda: self.p1,
            0x1064: lambda: int(p1.real) & (2**32 - 1),
            0x1068: lambda: int(p1.imag) & (2**32 - 1),
        }
        return answers[address]()

    def word(self, *, place: int) -> int:
        if place == 0:
            n = self.row_from % FRAME
            step = 12 if n in (0, FRAME - 1) else 24
            at = K[K % step == (12 * (n % 2) if step == 24 else 0)]
            at = np.r_[at[at >= HALF], at[at < HALF]]
            # the receiver takes most of the phase out before it stores a row
            turn = np.exp(1j * (0.4 * n + 1e-5 * n * at))
            z = self.cells[n, at] * self.h[at] * turn
            z += self.noise * self.rng.normal(0, 1, (2, len(at))).T @ [1, 1j]
            self.stored = np.rint(z)
        z = self.stored[place]
        return (int(z.real) & 0x3FFFF) << 18 | int(z.imag) & 0x3FFFF


def test_start_finds_frame_offset_and_channel() -> None:
    offset = -3e-4  # 2.7 kHz
    air = Registers(offset=offset, noise=200)
    receiver = t2.Receiver(
        signal=example(), read=air.read, write=air.write, sleep=air.sleep
    )
    receiver.load()
    assert not any(air.eq)
    receiver.start()
    # in turns per sample, 1e-9 is 0.01 Hz
    assert abs(receiver.nco - offset) < 1e-9
    flat = np.array(air.eq) * air.h / (13273 * 2**14)
    # phase and place of the window are free
    slope = np.angle(np.vdot(flat[:HALF], flat[HALF:-1])) / HALF
    flat *= np.exp(-1j * slope * (K - HALF))
    flat /= flat.mean()
    assert 10 * np.log10(np.mean(abs(flat - 1) ** 2)) < -28


def bench(*, tmp: Path, sig: t2.Signal, samples: int) -> str:
    """dvbt2_remod with the settings of the program; writes the rows of the pilots, the output and the error of the cells."""
    regs = dict(t2.settings(sig=sig))
    field_of = {
        "qam": (0xE0, 0, 2),
        "track_clock": (0xE0, 6, 1),
        "row_auto": (0xE0, 7, 1),
        "frame_len": (0x1A0, 0, 12),
        "n_p2": (0x1A0, 12, 4),
        "guard": (0x1A0, 16, 7),
        "closing": (0x1A0, 23, 1),
        "gap": (0x1A4, 0, 13),
        "dx": (0x1A4, 16, 5),
        "dy": (0x1A4, 24, 5),
        "half": (0x1A8, 0, sig.log2_n),
        "recip": (0x1AC, 0, 18),
        "m_mid": (0x1B0, 0, 7),
        "m_low": (0x1B0, 8, 7),
        "prbs_mid": (0x1B4, 0, 11),
        "prbs_low": (0x1B4, 16, 11),
        "amp_sp": (0x1B8, 0, 18),
        "amp_cp": (0x1BC, 0, 18),
    }
    ports = ", ".join(
        f".{name}({width}'d{regs[a] >> low & (1 << width) - 1})"
        for name, (a, low, width) in field_of.items()
    )
    text = """
module tb;
    localparam T = TABLE, S = SAMPLES;
    reg clk = 0, rst = 1, run = 0, iv = 0, done = 0;
    always #5 clk = ~clk;
    reg [55:0] tab[0:T-1];
    reg [55:0] d = 0;
    reg [31:0] x[0:S-1];
    reg signed [15:0] ir = 0, ii = 0;
    wire ov, oe, late, ovf, sv, rv;
    wire signed [15:0] qr, qi;
    wire signed [17:0] rr, ri;
    wire [47:0] pe, pr;
    wire [11:0] rn, sn;
    reg [10:0] ra = 0;
    integer i = 0, j, f, g;
    dvbt2_remod #(.LOG2_N(14)) dut (
        PORTS, .clk(clk), .rst(rst), .run(run), .nco(32'd0), .dc_zero(1'b0), .tw_we(d[55:52] == 1), .eq_we(d[55:52] == 2),
        .kind_we(d[55:52] == 3), .pn_we(d[55:52] == 4), .tw_addr(d[51:36]), .eq_addr(d[51:36]), .tab_a(d[35:18]), .tab_b(d[17:0]),
        .in_valid(iv), .in_re(ir), .in_im(ii), .out_valid(ov), .out_end(oe), .out_re(qr), .out_im(qi), .row_first(7'd0), .row_done(done),
        .row_valid(rv), .row_no(rn), .row_adr(ra), .row_data({rr, ri}), .late(late), .ovf(ovf), .sym_valid(sv), .sym_no(sn),
        .mer_err_pwr(pe), .mer_ref_pwr(pr)
    );
    always @(negedge clk) begin
        if (ov) $fwrite(f, "%0d %0d\\n", qr, qi);
        if (sv) $fwrite(g, "-1 %0d %0d\\n", late | ovf, sn);
    end
    initial forever begin
        @(negedge clk);
        if (rv) begin
            for (j = 0; j < ROWS; j = j + 1) begin ra = j; @(negedge clk); $fwrite(g, "%0d %0d %0d\\n", rn, rr, ri); end
            done = 1; @(negedge clk); done = 0;
        end
    end
    initial begin
        $readmemh("DIR/tab.hex", tab); $readmemh("DIR/x.hex", x);
        f = $fopen("DIR/out.txt", "w"); g = $fopen("DIR/rows.txt", "w");
        repeat (4) @(negedge clk);
        rst = 0;
        for (i = 0; i < T; i = i + 1) begin d = tab[i]; @(negedge clk); end
        d = 0; run = 1; @(negedge clk);
        for (i = 0; i < S; i = i + 1) begin
            iv = 1; {ir, ii} = x[i]; @(negedge clk);
            iv = 0; repeat (5) @(negedge clk);
        end
        $fclose(f); $fclose(g);
        $finish;
    end
endmodule
"""
    size = len((tmp / "tab.hex").read_text().split())
    text = text.replace("TABLE", str(size)).replace("SAMPLES", str(samples))
    return text.replace("ROWS", "1161").replace("PORTS", ports).replace("DIR", str(tmp))


def table_file(*, writes: list[t2.Write]) -> str:
    """Table writes as words for the bench: number of the table, address, both values."""
    number = {0xC8: 1, 0xCC: 2, 0x1C0: 3, 0x1C4: 4}
    at, high, out = 0, 0, []
    for address, value in writes:
        if address == 0x10:
            at = value
        elif address == 0x20:
            high = value
        else:
            if address in number:
                word = number[address] << 52 | at << 36 | high << 18 | value & 0x3FFFF
                out.append(f"{word:x}")
            at += 1
    return "\n".join(out) + "\n"


@pytest.mark.slow
def test_pilots_become_an_equaliser(tmp_path: Path) -> None:
    """A real signal size with echoes: first without an equaliser for the pilots, then with the one that the program makes of them."""
    if shutil.which("verilator") is None:
        pytest.skip("needs Verilator")
    rng = np.random.default_rng(6)
    sig = example()
    bins = np.zeros((FRAME, FFT), complex)
    bins[:, K - HALF] = transmitted(rng=rng)
    t = np.fft.ifft(bins, axis=1) * FFT * 3000 / np.sqrt(len(K))
    frame = np.hstack([t[:, -GUARD:], t]).ravel()
    sent = np.concatenate([frame, np.zeros(2048), frame[: 2 * sig.symbol + 9]])
    paths = [np.roll(sent, d) * a for d, a in zip(DELAYS, SIZES, strict=True)]
    air = np.sum(paths, axis=0)
    # 0.5 Hz off and noise 35 dB down
    air = air * np.exp(2j * np.pi * 5e-8 * np.arange(len(air)))
    air += rng.normal(0, 3000 * 10 ** (-35 / 20) / np.sqrt(2), (2, len(air))).T @ [
        1,
        1j,
    ]
    pairs = zip(np.rint(air.real), np.rint(air.imag), strict=True)
    (tmp_path / "x.hex").write_text(
        "".join(f"{(int(a) & 0xFFFF) << 16 | int(b) & 0xFFFF:x}\n" for a, b in pairs)
    )
    equaliser = t2.Equaliser(sig=sig)
    z = np.zeros(sig.carriers, complex)
    for turn in range(2):
        writes = t2.tables(sig=sig) + t2.two_values(address=0xCC, z=z)
        (tmp_path / "tab.hex").write_text(table_file(writes=writes))
        run_text(tmp=tmp_path, bench=bench(tmp=tmp_path, sig=sig, samples=len(air)))
        rows = np.loadtxt(tmp_path / "rows.txt")
        assert not rows[rows[:, 0] < 0, 1].any()
        if turn == 0:
            for number in range(3):
                got = rows[rows[:, 0] == number][:1161]
                equaliser.add(number=number, row=got[:, 1] + 1j * got[:, 2])
            z = equaliser.table()
    out = np.loadtxt(tmp_path / "out.txt")
    out = (out[:, 0] + 1j * out[:, 1])[2 * sig.symbol :][: len(frame)]
    out = out.reshape(FRAME, -1)
    for n in (1, 2, 3):
        want = frame.reshape(FRAME, -1)[n]
        # phase and place of the window are free
        spec = np.fft.fft(out[n, GUARD:])[K - HALF]
        want = np.fft.fft(want[GUARD:])[K - HALF]
        like = spec * np.conj(want)
        slope = np.angle(np.vdot(like[:HALF], like[HALF:-1])) / HALF
        spec = spec * np.exp(-1j * slope * (K - HALF))
        gain = np.vdot(want, spec) / np.vdot(want, want)
        error = np.mean(abs(spec / gain - want) ** 2) / np.mean(abs(want) ** 2)
        assert 10 * np.log10(error) < -45, n
