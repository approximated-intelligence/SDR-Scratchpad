"""The register port of hf_core, and FST4, FST4W, FT8, FT4 and MSK144 frames from tones to the message through it."""

from pathlib import Path

import numpy as np
import pytest
import test_rtl_q65 as q65
from rtl_bench import ROM
from rtl_bus import Bus
from test_rtl_fec import rs_encode
from test_rtl_ldpc import code

SCRAMBLER = (
    "01001010010111101000100110110100101100001000101001111001010101011011111000101"
)


def hex_words(*, name: str) -> list[int]:
    return [int(w, 16) for w in (ROM / name).read_text(encoding="utf-8").split()]


def check_bits(*, bits: np.ndarray, width: int, poly: int) -> np.ndarray:
    """Remainder of the bits, followed by width zeros, by the generator x**width + poly."""
    reg = 0
    for b in [*bits, *[0] * width]:
        top = reg >> (width - 1)
        reg = (reg << 1 | int(b)) & ((1 << width) - 1)
        reg ^= poly if top else 0
    return np.array([int(c) for c in f"{reg:0{width}b}"])


def word_bits(*, words: np.ndarray, count: int) -> np.ndarray:
    return np.array([int(words[i // 32]) >> (i % 32) & 1 for i in range(count)])


def test_settings_read_back_and_early_writes_show(tmp_path: Path) -> None:
    bus = Bus()
    bus.get(address=0x000)
    places = {
        0x008: 0x3FFFF,
        0x00C: 6,
        0x020: 0x12345678,
        0x034: 0x10110,
        0x044: 38,
        0x064: 0xFFFFFFF,
        0x074: 0x65B,
        0x0E0: 77,
    }
    for a, v in places.items():
        bus.put(address=a, value=v)
    for a in places:
        bus.get(address=a)
    bus.put(address=0x10, value=0)
    bus.put(address=0x1C, value=1)
    bus.get(address=0x10)
    bus.get(address=0x3C)
    # a place that the filter does not have
    bus.put(address=0x10, value=9999)
    bus.put(address=0x1C, value=1)
    bus.get(address=0x3C)
    bus.put(address=0x3C, value=0xFFFF)
    bus.get(address=0x3C)
    # a soft bit while the decoder runs
    bus.put(address=0x04, value=1 << 2)
    bus.put(address=0x50, value=0)
    bus.get(address=0x3C)
    got = bus.run(tmp=tmp_path)
    assert got[0] == 0x4846444D
    assert list(got[1 : 1 + len(places)]) == list(places.values())
    assert list(got[1 + len(places) :]) == [1, 0, 8, 0, 1 << 9]


FSK_MODES = {
    # tones, symbols, bits per symbol, code, check bits, polynomial, payload, zero bits after it, points, ROM of the sync symbols
    "FT8": (8, 79, 3, "ft8_174_91", 14, 0x2757, 77, 5, 0.42),
    "FT4": (4, 103, 2, "ft8_174_91", 14, 0x2757, 77, 5, 0.5),
    "FST4": (4, 160, 2, "fst4_240_101", 24, 0x65B, 77, 0, 0.46),
    "FST4W": (4, 160, 2, "fst4w_240_74", 24, 0x65B, 50, 0, 0.56),
}


@pytest.mark.parametrize("mode", FSK_MODES)
def test_fsk_mode_from_tones_to_message(tmp_path: Path, mode: str) -> None:
    tones, length, per_symbol, name, width, poly, payload, zeros, sigma = FSK_MODES[
        mode
    ]
    g, ends, cols = code(name=name)
    k, n = g.shape
    rng = np.random.default_rng(21)
    message = rng.integers(0, 2, payload)
    mask = (
        np.array([int(c) for c in SCRAMBLER])
        if mode in {"FT4", "FST4"}
        else np.zeros(payload, dtype=int)
    )
    sent = message ^ mask
    check = check_bits(
        bits=np.r_[sent, np.zeros(zeros, dtype=int)], width=width, poly=poly
    )
    word = np.r_[sent, check] @ g % 2
    gray = {8: [0, 1, 3, 2, 5, 6, 4, 7], 4: [0, 1, 3, 2]}[tones]
    values = word.reshape(-1, per_symbol) @ (1 << np.arange(per_symbol)[::-1])
    places = hex_words(name=f"{mode.lower().rstrip('w')}_sync_pos.hex")
    costas = hex_words(name=f"{mode.lower().rstrip('w')}_sync_tone.hex")
    if mode == "FT4":
        # the ROM counts the ramp symbol before the frame
        places = [p - min(places) for p in places]
    frame = np.full(length, -1)
    frame[places] = costas
    data_at = np.flatnonzero(frame < 0)
    assert len(data_at) == len(values)
    frame[data_at] = np.array(gray)[values]
    # one symbol per 60 samples, tones on neighbouring bins from 5 on, continuous phase, the frame begins 23 symbols late
    points, first, late = 60, 5, 23
    turn = np.concatenate(
        [[0], np.cumsum(np.repeat((frame + first) / points, points))]
    )[:-1]
    air = np.exp(2j * np.pi * turn).reshape(length, points)
    air = np.roll(air, late, axis=0)
    noise = rng.normal(0, sigma * np.sqrt(points / 2), (2, length, points))
    x = np.rint(1500 * (air + noise[0] + 1j * noise[1])).clip(-32768, 32767)

    # first pass: the spectrum of every symbol
    bus = Bus()
    stages = hex_words(name="fft_60_stages.hex")
    bus.table(address=0xD0, words=stages)
    bus.table(
        address=0xD4,
        words=[
            (w >> 20 & 0xFFFF) << 16 | (w >> 2 & 0xFFFF)
            for w in hex_words(name="fft_60_tw.hex")
        ],
    )
    bus.table(address=0xD8, words=hex_words(name="fft_60_rev.hex"))
    bus.put(address=0x38, value=len(stages) << 16 | points)
    for row in x:
        for i, z in enumerate(row):
            bus.put(address=0xC0, value=i << 16 | int(z.real) & 0xFFFF)
            bus.put(address=0xC4, value=i << 16 | int(z.imag) & 0xFFFF)
        bus.put(address=0x04, value=1 << 10)
        bus.wait(mask=1 << 10)
        bus.get(address=0x5000 + 4 * first, count=tones)
    bus.get(address=0x3C)
    got = bus.run(tmp=tmp_path)
    assert got[-1] == 0
    raw = got[:-1].reshape(length, tones)
    spectrum = ((raw >> 16 ^ 0x8000) - 0x8000) + 1j * ((raw & 0xFFFF ^ 0x8000) - 0x8000)
    power = abs(spectrum) ** 2

    # second pass: where the frame begins
    bus = Bus()
    bus.table(address=0x58, words=places)
    bus.table(address=0x5C, words=costas)
    bus.put(address=0x54, value=len(places) << 16 | length)
    for i, p in enumerate(power):
        best = int(np.argmax(p))
        bus.put(
            address=0x90,
            value=(i == length - 1) << 31 | best << 24 | min(int(p[best]), 0xFFFFFF),
        )
        bus.wait(mask=1 << 12)
    bus.get(address=0x1004)
    bus.get(address=0x1024)
    # soft bits, decoder, check
    power = np.roll(power, -late, axis=0)[data_at]
    size = np.sqrt(power)
    soft = np.zeros((len(values), per_symbol))
    for b in range(per_symbol):
        ones = np.array([v >> (per_symbol - 1 - b) & 1 for v in range(tones)]) == 1
        bins = np.array(gray)
        soft[:, b] = size[:, bins[~ones]].max(axis=1) - size[:, bins[ones]].max(axis=1)
    soft = np.rint(soft.ravel() * 10 / np.std(soft)).clip(-31, 31).astype(int)
    assert ((soft < 0) != word).sum() >= 1, "the test has to be a test"
    bus.table(address=0x48, words=ends)
    bus.table(address=0x4C, words=cols)
    bus.put(address=0x44, value=n - k)
    for i, s in enumerate(soft):
        bus.put(address=0x50, value=i << 8 | int(s) & 63)
    bus.put(address=0x04, value=1 << 2)
    bus.wait(mask=1 << 2)
    bus.get(address=0x1004)
    bus.get(address=0x3000, count=8)
    bus.get(address=0x3C)
    got = bus.run(tmp=tmp_path)
    assert got[0] >> 8 == 1
    assert got[1] == late
    assert got[2] & 1
    decoded = word_bits(words=got[3:11], count=n)
    assert np.flatnonzero(decoded != word).tolist() == []
    assert got[11] == 0

    # third pass: the CRC of what came out
    bus = Bus()
    bus.put(address=0x74, value=poly)
    bus.put(address=0x7C, value=width)
    bus.put(address=0x04, value=1 << 6)
    for part in np.array_split(np.r_[decoded[:payload], np.zeros(zeros, dtype=int)], 5):
        value = int("".join(map(str, part)), 2)
        bus.put(address=0x80, value=(len(part) - 1) << 24 | value)
        bus.wait(mask=1 << 6)
    bus.get(address=0x1020)
    (crc,) = bus.run(tmp=tmp_path)
    assert f"{crc:0{width}b}" == "".join(map(str, decoded[payload:k]))
    assert (decoded[:payload] ^ mask == message).all()


def test_msk144_from_antenna_to_message(tmp_path: Path) -> None:
    g, ends, cols = code(name="msk144_128_90")
    rng = np.random.default_rng(31)
    message = rng.integers(0, 2, 77)
    check = check_bits(
        bits=np.r_[message, np.zeros(6, dtype=int)], width=13, poly=0x15D7
    )
    word = np.r_[message, check] @ g % 2
    sync = np.array([0, 1, 1, 1, 0, 0, 1, 0])
    frame = 2 * np.r_[sync, word[:48], sync, word[48:]] - 1
    # 2000 bit/s, half-sine pulses of two bits: even bits on Q, odd bits on I; 60 kHz, 1500 Hz tone in the middle, frames repeat
    rate, per_bit = 60000, 30
    pulse = np.sin(np.pi * np.arange(2 * per_bit) / (2 * per_bit))
    size = 144 * per_bit
    rails = np.zeros((2, size))
    for n, b in enumerate(frame):
        rails[n % 2, (np.arange(2 * per_bit) + (n - 1) * per_bit) % size] += b * pulse
    base = np.tile(rails[1] + 1j * rails[0], 2)
    t = np.arange(len(base))
    air = 4000 * np.real(base * np.exp(2j * np.pi * (1500 * t / rate + 0.13)))
    air = np.rint(np.roll(air, 1234) + rng.normal(0, 8500, len(air))).clip(
        -32768, 32767
    )

    bus = Bus()
    period = 40
    turn = np.exp(-2j * np.pi * np.arange(period) * 1500 / rate) * 32767
    bus.put(address=0x0C, value=period)
    bus.table(
        address=0x14,
        words=[(round(z.imag) & 0xFFFF) << 16 | round(z.real) & 0xFFFF for z in turn],
    )
    n = np.arange(75) - 37
    taps = np.rint(
        2**17 * np.sinc(n * 3200 / rate) * np.hamming(75) * 3200 / rate
    ).astype(int)
    bus.table(address=0x1C, words=[int(c) for c in taps])
    for i, x in enumerate(air):
        bus.sample(value=complex(x, 0), clocks=40)
        if i % 5 == 4:
            bus.get(address=0x1040, count=2)
    bus.get(address=0x3C)
    got = bus.run(tmp=tmp_path, params={"LO_PERIOD": period, "HAS": 1})
    assert got[-1] == 0
    pairs = got[:-1].reshape(-1, 2)
    w = pairs[pairs[:, 0] >> 31 == 1][:, 1]
    z = ((w >> 16 ^ 0x8000) - 0x8000) + 1j * ((w & 0xFFFF ^ 0x8000) - 0x8000)
    # the processor's part: the sync words give place and phase, matched filters the soft bits
    short = np.sin(np.pi * np.arange(12) / 12)
    model = np.zeros(144 * 6, complex)
    for i, b in enumerate(frame):
        if i % 56 < 8 and i < 64:
            model[(np.arange(12) + (i - 1) * 6) % 864] += (
                b * short * (1 if i % 2 else 1j)
            )
    match = np.array([np.vdot(model, z[k : k + 864]) for k in range(len(z) - 864)])
    begin = int(np.argmax(abs(match)))
    rx = z[begin : begin + 864] * np.exp(-1j * np.angle(match[begin]))
    soft = np.zeros(144)
    for i in range(144):
        part = rx[(np.arange(12) + (i - 1) * 6) % 864] @ short
        soft[i] = part.real if i % 2 else part.imag
    soft = -np.r_[soft[8:56], soft[64:]]
    soft = np.rint(soft * 10 / np.std(soft)).clip(-31, 31).astype(int)
    assert ((soft < 0) != word).sum() >= 1, "the test has to be a test"
    bus = Bus()
    bus.table(address=0x48, words=ends)
    bus.table(address=0x4C, words=cols)
    bus.put(address=0x44, value=38)
    for i, s in enumerate(soft):
        bus.put(address=0x50, value=i << 8 | int(s) & 63)
    bus.put(address=0x04, value=1 << 2)
    bus.wait(mask=1 << 2)
    bus.get(address=0x1004)
    bus.get(address=0x3000, count=4)
    bus.put(address=0x74, value=0x15D7)
    bus.put(address=0x7C, value=13)
    bus.put(address=0x04, value=1 << 6)
    for part in np.array_split(np.r_[message, np.zeros(6, dtype=int)], 5):
        bus.put(
            address=0x80, value=(len(part) - 1) << 24 | int("".join(map(str, part)), 2)
        )
        bus.wait(mask=1 << 6)
    bus.get(address=0x1020)
    got = bus.run(tmp=tmp_path)
    assert got[0] & 1
    assert np.flatnonzero(word_bits(words=got[1:5], count=128) != word).tolist() == []
    assert f"{got[5]:013b}" == "".join(map(str, check))


def test_codes_of_the_other_modes(tmp_path: Path) -> None:
    """PSK31 convolutional code, a Golay word, a Reed-Solomon word and a Hadamard block through the registers."""
    rng = np.random.default_rng(41)
    bus = Bus()
    data = np.r_[rng.integers(0, 2, 90), np.zeros(6, dtype=int)]
    bus.put(address=0x64, value=0x17 << 7 | 0x19)
    bus.put(address=0x04, value=1 << 5)
    state = 0
    for i, b in enumerate(data):
        state = (state << 1 | int(b)) & 31
        pair = [5 - 10 * ((state & p).bit_count() & 1) for p in (0x19, 0x17)]
        if i % 9 == 4:
            pair[0] = -pair[0]
        bus.put(address=0x70, value=(pair[1] & 15) << 4 | pair[0] & 15)
    bus.put(address=0x04, value=1 << 11)
    bus.wait()
    bus.get(address=0x104C, count=len(data) + 1, step=0)
    bus.put(address=0x30, value=0xABC << 12)
    bus.put(address=0x04, value=1 << 4)
    bus.wait()
    bus.get(address=0x101C)
    x = rng.integers(-3000, 3000, 64)
    for i, v in enumerate(x):
        bus.put(address=0x40, value=i << 16 | int(v) & 0xFFFF)
    bus.put(address=0x04, value=1 << 1)
    bus.wait()
    bus.get(address=0x2000, count=64)
    got = bus.run(tmp=tmp_path)
    assert (got[: len(data)] == (data | 1 << 31)).all()
    assert got[len(data)] == 0
    enc = int(got[len(data) + 1])
    assert enc >> 12 == 0xABC
    assert enc.bit_count() >= 8
    h = np.array([[1]])
    for _ in range(6):
        h = np.block([[h, h], [h, -h]])
    back = np.where(got[-64:] >> 31, got[-64:] - 2**32, got[-64:])
    assert (back == h @ x).all()

    word = rng.integers(0, 256, 40)
    bus = Bus()
    sent = np.array(rs_encode(data=[int(v) for v in word], n_par=16, first=1, bits=8))
    wrong = sent.copy()
    wrong[[3, 17, 44]] ^= [9, 200, 31]
    bus.put(address=0x34, value=1 << 16 | 16)
    for i, v in enumerate(wrong):
        bus.put(address=0x60, value=(i == len(wrong) - 1) << 8 | int(v))
    bus.ops += [1 << 48 | 0x1000 << 32] * 1500
    bus.get(address=0x3C)
    bus.get(address=0x1048, count=len(sent), step=0)
    error, *got = bus.run(tmp=tmp_path)[-len(sent) - 1 :]
    got = np.array(got)
    assert error == 0
    assert (got >> 31).all()
    assert [
        (i, int(got[i] >> 8), int(got[i] & 255), int(sent[i]))
        for i in range(56)
        if got[i] & 255 != sent[i]
    ] == []
    assert (got >> 16 & 31 == 3).all()


def test_q65_through_the_registers(tmp_path: Path) -> None:
    rng = np.random.default_rng(66)
    symbols = [int(v) for v in rng.integers(0, 64, 13)]
    word = q65.encode(message=symbols + q65.check_symbols(symbols=symbols))
    noise = (rng.normal(size=(65, 64)) + 1j * rng.normal(size=(65, 64))) / np.sqrt(2)
    noise[np.arange(65), word] += 2.0
    like = np.i0(4 * abs(noise))
    like = np.rint(65535 * like / like.max(axis=1, keepdims=True)).astype(int)
    bus = Bus()
    bus.table(address=0xF4, words=[i << 6 | w for i, w in q65.steps()])
    for n, v in enumerate(like.ravel()):
        bus.put(address=0xF0, value=n << 16 | int(v))
    bus.put(address=0x04, value=1 << 13)
    bus.wait()
    bus.get(address=0x1050)
    bus.get(address=0x6000, count=15)
    # the transform is free again
    for n in range(64):
        bus.put(address=0x40, value=n << 16 | (0xFFFF if n == 0 else 0))
    bus.put(address=0x04, value=1 << 1)
    bus.wait()
    bus.get(address=0x2014)
    got = bus.run(tmp=tmp_path)
    assert got[0] >> 31
    assert got[1:16].tolist() == word[:15]
    assert got[16] == 0xFFFFFFFF
