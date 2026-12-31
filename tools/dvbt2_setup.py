"""Sets up dvbt2_ref behind the registers of broadcast_core for a DVB-T2 transmitter and keeps its equaliser up to date.

signal() describes the transmitter, from the L1 signalling or a list of transmitters; this program does not read L1. Receiver does the rest:

    receiver = Receiver(signal=signal(...), read=read, write=write, sleep=time.sleep)
    receiver.load()    # tables and settings
    receiver.start()   # finds P1, sets the carrier offset, starts at a frame, measures the channel
    receiver.follow()  # again and again: the channel changes

read(address) and write(address, value) reach the registers. Tuner, antenna weights and gains of band 0 have to be set before, and the signal
in front of the receiver should have about 2000 to 4000 rms: pilots are up to 8/3 larger than the other cells, echoes add to that.
Frames have to follow each other without other parts (FEF) between them.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from types import MappingProxyType

import numpy as np
from dvbt2_tables import CONTINUAL, FRAME_SEQUENCE, RESERVED_16K, RESERVED_32K

P1 = 2048
RATE = 64e6 / 7
UNIT = 13273  # a cell of size 1 behind the equaliser
GUARDS = MappingProxyType({"1/128": 2, "1/32": 8, "1/16": 16, "19/256": 19, "1/8": 32, "19/128": 38, "1/4": 64})  # fmt: skip
QAM = MappingProxyType({4: 0, 16: 1, 64: 2, 256: 3})
# distance of the scattered pilots in a symbol and symbols until they repeat, for PP1 to PP8
PATTERNS = MappingProxyType({1: (3, 4), 2: (6, 2), 3: (6, 4), 4: (12, 2), 5: (12, 4), 6: (24, 2), 7: (24, 4), 8: (6, 16)})  # fmt: skip
SCATTERED = MappingProxyType({1: 4 / 3, 2: 4 / 3, 3: 7 / 4, 4: 7 / 4, 5: 7 / 3, 6: 7 / 3, 7: 7 / 3, 8: 7 / 3})  # fmt: skip
# the last symbol of a frame is an ordinary one with these, and always with PP8
NO_CLOSING = frozenset({("1/128", 7), ("1/32", 4), ("1/16", 2), ("19/256", 2)})

Write = tuple[int, int]


@dataclass(frozen=True, kw_only=True)
class Signal:
    """What the receiver has to know. Carriers count from the lowest one, k_ext of them are there only with extended carriers."""

    log2_n: int
    half: int
    k_ext: int
    prbs_skip: int
    guard: int
    dx: int
    dy: int
    size_p2: float
    size_scattered: float
    size_continual: float
    continual: tuple[int, ...]
    reserved: tuple[int, ...]
    closing: bool
    qam: int
    frame_len: int

    @property
    def carriers(self) -> int:
        return 2 * self.half + 1

    @property
    def symbol(self) -> int:
        return (1 << self.log2_n) + (self.guard << (self.log2_n - 8))

    @property
    def frame(self) -> int:
        """Samples from one P1 to the next."""
        return P1 + self.frame_len * self.symbol

    @property
    def delay(self) -> int:
        """Of the clean signal, in samples at 10 MS/s."""
        return (2 * self.symbol + P1) * 35 // 32


def signal(
    *,
    fft: int,
    extended: bool,
    guard: str,
    pattern: int,
    qam: int,
    symbols: int,
    reserved_tones: bool = False,
    rotated: bool = False,
) -> Signal:
    """fft 16 or 32, guard like "19/128", pattern 1 to 8 for PP1 to PP8, symbols: all of a frame with P2 and the closing one."""
    if rotated:
        raise ValueError(
            "rotated constellations need a memory chip, this receiver cannot use them"
        )
    if fft not in (16, 32):
        raise ValueError("only 16K and 32K")
    if fft == 32 and pattern in (1, 3, 5):
        raise ValueError(f"PP{pattern} does not exist with 32K")
    if not 2 <= symbols < 2624:
        raise ValueError("a frame has 2 to 2623 symbols")
    small = fft == 16
    ext = 144 if small else 288
    table = CONTINUAL[pattern]
    if small:
        found = {k % 13056 for k in table.both}
        more, tones = table.extended_16k, RESERVED_16K
    else:
        found = {*table.both, *table.only_32k}
        more, tones = table.extended_32k, RESERVED_32K
    dx, dy = PATTERNS[pattern]
    return Signal(
        log2_n=14 if small else 15,
        half=(6816 if small else 13632) + ext * extended,
        k_ext=ext * extended,
        prbs_skip=0 if extended else ext,
        guard=GUARDS[guard],
        dx=dx,
        dy=dy,
        size_p2=math.sqrt(31 if small else 37) / 5,
        size_scattered=SCATTERED[pattern],
        size_continual=8 / 3,
        continual=tuple(sorted(found | set(more if extended else ()))),
        reserved=tones if reserved_tones else (),
        closing=pattern != 8 and (guard, pattern) not in NO_CLOSING,
        qam=QAM[qam],
        frame_len=symbols,
    )


def prbs(*, count: int) -> np.ndarray:
    """States of the pilot generator x^11 + x^2 + 1, the pilot sign is bit 10."""
    state, out = 0x7FF, []
    for _ in range(count):
        out.append(state)
        state = (state << 1 & 0x7FF) | (state >> 10 ^ state >> 8) & 1
    return np.array(out)


def is_open(*, sig: Signal, number: int) -> bool:
    """P2 and closing symbols: not decided, with pilots of their own."""
    return number == 0 or (sig.closing and number == sig.frame_len - 1)


def row_carriers(*, sig: Signal, number: int) -> np.ndarray:
    """Carriers that the receiver stores of symbol number of a frame, in its order: from the middle up, then from the lowest up."""
    k = np.arange(sig.carriers)
    if number == 0:
        pilot = k % 12 == 0
    elif is_open(sig=sig, number=number):
        pilot = k % (24 if sig.dx == 24 else 12) == 0
    else:
        pilot = (k - sig.k_ext) % (sig.dx * sig.dy) == sig.dx * (number % sig.dy)
    return np.r_[k[pilot & (k >= sig.half)], k[pilot & (k < sig.half)]]


def frame_bits(*, count: int) -> np.ndarray:
    return np.unpackbits(np.frombuffer(FRAME_SEQUENCE, dtype=np.uint8))[:count]


def low_pass(*, up: int, down: int, count: int = 895) -> list[int]:
    n = np.arange(count) - (count - 1) / 2
    h = np.sinc(n / max(up, down)) * np.kaiser(count, 7) * up / max(up, down)
    words = np.rint(h * 2**17).clip(-(2**17), 2**17 - 1).astype(int).tolist()
    return [*words, *[0] * (-count % up)]


def one_value(*, address: int, words: list[int]) -> list[Write]:
    return [(0x10, 0), *((address, w & 0xFFFFFFFF) for w in words)]


def two_values(*, address: int, z: np.ndarray) -> list[Write]:
    first = np.rint(z.real).astype(int).tolist()
    second = np.rint(z.imag).astype(int).tolist()
    out = [(0x10, 0)]
    for a, b in zip(first, second, strict=True):
        out += [(0x20, a & 0x3FFFF), (address, b & 0x3FFFF)]
    return out


def tables(*, sig: Signal) -> list[Write]:
    """All tables but the equaliser."""
    coarse = np.arange(256) / 256
    fine = np.arange(1 << (sig.log2_n - 8)) / (1 << sig.log2_n)
    turn = (2**17 - 1) * np.exp(2j * np.pi * np.r_[coarse, fine])
    kind = np.zeros(sig.carriers, dtype=int)
    kind[list(sig.continual)] |= 1
    kind[list(sig.reserved)] |= 2
    bits = np.r_[
        frame_bits(count=sig.frame_len), np.zeros(-sig.frame_len % 16, dtype=np.uint8)
    ]
    chips = (bits.reshape(-1, 16) @ (1 << np.arange(16))).astype(int).tolist()
    return [
        *one_value(address=0xC0, words=low_pass(up=32, down=35)),
        *one_value(address=0xC4, words=low_pass(up=35, down=32)),
        *two_values(address=0xC8, z=turn),
        *one_value(address=0x1C0, words=kind.tolist()),
        *one_value(address=0x1C4, words=chips),
    ]


def settings(*, sig: Signal) -> list[Write]:
    period = sig.dx * sig.dy
    state = prbs(count=sig.prbs_skip + sig.half + 1)
    lowest, middle = int(state[sig.prbs_skip]), int(state[-1])
    remainders = (sig.half - sig.k_ext) % period | (-sig.k_ext % period) << 8
    unity = 15 << 18 | 32768
    # clean copy on, follow the converter clock, store the scattered pilots of the symbols
    control = sig.qam | 1 << 4 | 1 << 6 | 1 << 7
    return [
        (0xD0, unity),
        (0xD4, unity),
        (0xE0, control),
        (0x1A0, sig.frame_len | 1 << 12 | sig.guard << 16 | int(sig.closing) << 23),
        (0x1A4, P1 | sig.dx << 16 | sig.dy << 24),
        (0x1A8, sig.half),
        (0x1AC, round(2**26 / sig.half)),
        (0x1B0, remainders),
        (0x1B4, middle | lowest << 16),
        (0x1B8, round(UNIT * sig.size_scattered)),
        (0x1BC, round(UNIT * sig.size_continual)),
        (0x1C8, sig.delay),
        (0x1CC, sig.frame + 4096),
    ]


def carrier_offset(*, peak: complex) -> float:
    """Cycles per sample at 64/7 MS/s, from the product at the end of P1. Right for up to 1/2048, 4.4 kHz."""
    turns = float(np.angle(peak)) / (2 * math.pi) - 542 / 1024
    return (turns - round(turns)) / 1024


def signed(*, word: int, bits: int) -> int:
    word &= (1 << bits) - 1
    return word - (1 << bits) if word >> (bits - 1) else word


@dataclass(kw_only=True)
class Equaliser:
    """Channel at every carrier from the pilots of the symbols, and the table for the receiver.

    Echoes may come as late as the guard interval allows; the receiver starts its window a quarter of it early. Between the pilots the channel is
    estimated with the smallest mean square error for echoes anywhere in that range (Wiener filter), noise is the power behind the
    channel power.
    """

    sig: Signal
    noise: float = 0.003
    measured: np.ndarray = field(init=False)
    known: np.ndarray = field(init=False)
    channel: np.ndarray | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        self.measured = np.zeros(self.sig.carriers, complex)
        self.known = np.zeros(self.sig.carriers, dtype=bool)
        self.sign = 1 - 2 * (
            prbs(count=self.sig.prbs_skip + self.sig.carriers)[self.sig.prbs_skip :]
            >> 10
        )

    def add(self, *, number: int, row: np.ndarray) -> None:
        """row: the stored pilots of symbol number of a frame, as row_carriers names them."""
        sig = self.sig
        k = row_carriers(sig=sig, number=number)
        size = sig.size_p2 if number == 0 else sig.size_scattered
        flip = 1 - 2 * int(frame_bits(count=sig.frame_len)[number])
        z = row[: len(k)] / (size * flip * self.sign[k])
        if self.channel is not None:
            # phase and place against what is known already; both move from symbol to symbol
            seen = z * np.conj(self.channel[k])
            low, high = seen[k < sig.half].sum(), seen[k >= sig.half].sum()
            slope = np.angle(high * np.conj(low)) / sig.half
            middle = np.angle((seen * np.exp(-1j * slope * (k - sig.half))).sum())
            z = z * np.exp(-1j * (middle + slope * (k - sig.half)))
        old = self.known[k]
        self.measured[k] = np.where(old, (self.measured[k] + z) / 2, z)
        self.known[k] = True
        self.channel = self.between()

    def between(self, *, taps: int = 16) -> np.ndarray:
        n = 1 << self.sig.log2_n
        width = self.sig.guard << (self.sig.log2_n - 8)

        def alike(distance: np.ndarray) -> np.ndarray:
            return np.sinc(distance * width / n) * np.exp(
                -2j * np.pi * distance * width / 4 / n
            )

        at = np.flatnonzero(self.known)
        taps = min(taps, len(at))
        k = np.arange(self.sig.carriers)
        first = np.clip(np.searchsorted(at, k) - taps // 2, 0, len(at) - taps)
        near = first[:, None] + np.arange(taps)
        # the same distances come again and again
        kinds, which = np.unique(at[near] - k[:, None], axis=0, return_inverse=True)
        cross = alike(kinds[:, None, :] - kinds[:, :, None]) + self.noise * np.eye(taps)
        weights = np.linalg.solve(cross, alike(-kinds)[:, :, None])[:, :, 0]
        return (weights[which.ravel()] * self.measured[at][near]).sum(axis=1)

    def table(self) -> np.ndarray:
        if self.channel is None:
            raise ValueError("no pilots yet")
        eq = UNIT * 2**14 / np.where(self.channel == 0, 1, self.channel)
        # holes of the channel: the table has 18 bits
        return eq / np.maximum(1, abs(eq) / (2**17 - 1))


@dataclass(kw_only=True)
class Receiver:
    signal: Signal
    read: Callable[[int], int]
    write: Callable[[int, int], None]
    sleep: Callable[[float], None]
    equaliser: Equaliser = field(init=False)
    nco: float = 0.0

    def __post_init__(self) -> None:
        self.equaliser = Equaliser(sig=self.signal)

    def put(self, *, words: list[Write]) -> None:
        for address, value in words:
            self.write(address, value)

    def wait(self, *, bit: int, seconds: float) -> None:
        """Until a bit of STATUS is set."""
        step = self.signal.symbol / RATE / 4
        for _ in range(math.ceil(seconds / step) + 1):
            if self.read(0x1000) >> bit & 1:
                return
            self.sleep(step)
        raise TimeoutError(f"STATUS bit {bit} does not come")

    def load(self) -> None:
        self.write(0x14, self.read(0x14) & ~4)
        self.put(words=tables(sig=self.signal) + settings(sig=self.signal))
        empty = np.zeros(self.signal.carriers, complex)
        self.put(words=two_values(address=0xCC, z=empty))

    def tune(self, *, offset: float) -> None:
        """offset in cycles per sample."""
        self.nco = offset
        self.write(0xD8, round(offset * 2**32) & 0xFFFFFFFF)

    def start(self) -> None:
        self.write(0x14, self.read(0x14) | 4)
        self.write(0x1C, 1 << 5)
        frame = self.signal.frame
        self.wait(bit=3, seconds=2 * (frame + 4096) / RATE)
        real, imag = (signed(word=self.read(a), bits=32) for a in (0x1064, 0x1068))
        self.tune(offset=carrier_offset(peak=complex(real, imag)))
        behind = self.read(0x1008) + self.signal.symbol // 2 - self.read(0x1060)
        self.write(0xDC, self.read(0x1060) + (behind // frame + 1) * frame)
        self.write(0x1C, 1 << 4)
        # P2 has the closest pilots, one symbol of it is enough to follow the phase
        self.follow(only_first=True)
        self.fine_tune()
        self.follow()

    def row(self) -> tuple[int, np.ndarray]:
        """The next symbol that the receiver stores: its number in the frame and its pilots."""
        self.write(0x1C, 1 << 6)
        self.wait(bit=4, seconds=8 * self.signal.symbol / RATE)
        number = self.read(0x106C) >> 16
        out = []
        for i in range(len(row_carriers(sig=self.signal, number=number))):
            if i % 1024 == 0:
                self.write(0x1D0, i // 1024 << 8)
            at = 0x6000 + 8 * (i % 1024)
            word = self.read(at) | self.read(at + 4) << 32
            out.append(
                complex(signed(word=word >> 18, bits=18), signed(word=word, bits=18))
            )
        return number, np.array(out)

    def follow(self, *, only_first: bool = False) -> None:
        """Measures the pilots of all places once and writes the equaliser."""
        wanted = {0} if only_first else set(range(self.signal.dy))
        for _ in range(8 * self.signal.frame_len):
            number, row = self.row()
            place = number if only_first else number % self.signal.dy
            if place not in wanted:
                continue
            if is_open(sig=self.signal, number=number) and not only_first:
                continue
            self.equaliser.add(number=number, row=row)
            wanted.discard(place)
            if not wanted:
                break
        else:
            raise TimeoutError("not all pilots seen")
        self.put(words=two_values(address=0xCC, z=self.equaliser.table()))

    def phase(self) -> tuple[int, int, int]:
        """Counter of the symbols, place in the frame and phase, all from the same symbol."""
        while True:
            before = self.read(0x100C) & 0xFFFF
            place = self.read(0x106C) & 0xFFFF
            phase = self.read(0x1010)
            if self.read(0x100C) & 0xFFFF == before:
                return before, place, phase

    def fine_tune(self) -> None:
        """What the phase turns from one symbol to the next is left of the carrier offset."""
        seen, _, phase = self.phase()
        self.sleep(2 * self.signal.symbol / RATE)
        for _ in range(200):
            number, place, now = self.phase()
            # P1 lies between two frames
            if number == (seen + 1) & 0xFFFF and place:
                turn = signed(word=now - phase, bits=32) / 2**32
                self.tune(offset=self.nco + turn / self.signal.symbol)
                return
            seen, phase = number, now
            self.sleep(self.signal.symbol / RATE / 4)
        raise TimeoutError("the symbols go by too fast for these registers")

    def quality(self) -> float:
        """Distance of the cells from their levels in dB. Wrong decisions make it look better than it is."""
        low = [self.read(a) for a in (0x1018, 0x101C, 0x1020, 0x1024)]
        error, power = low[0] | low[1] << 32, low[2] | low[3] << 32
        return 10 * math.log10(max(power, 1) / max(error, 1))
