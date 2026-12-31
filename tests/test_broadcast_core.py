"""broadcast_core through its registers: converter samples in, beams, sums, clean signal and recording out."""

from pathlib import Path

import numpy as np
import pytest
from rtl_bus import Bus, pairs, recorded
from test_rtl_dab import table as twiddles
from test_rtl_dvbt import inner_coder, outer_coder, symbols
from test_rtl_receivers import GAIN, dvbt_signal, low_pass

PLACE = 84  # where the receiver starts, in samples of its own rate


# low-pass of the tuner, 50 to 10 MS/s
TAPS = np.rint(
    2**17 * np.sinc((np.arange(75) - 37) / 5.6) * np.kaiser(75, 7) / 5.6
).astype(int)


def gain(*, mult: int, shift: int) -> int:
    return shift << 18 | mult


def tune(*, bus: Bus, band: int, period: int, cycles: int) -> None:
    """Oscillator, low-pass for 50 to 10 MS/s and gain 2: a real carrier of size a gives a signal of size a."""
    base = 0x40 * (band + 1)
    turn = np.exp(-2j * np.pi * np.arange(period) * cycles / period) * 32767
    bus.table(
        address=base,
        words=[(round(z.imag) & 0xFFFF) << 16 | round(z.real) & 0xFFFF for z in turn],
    )
    bus.table(address=base + 4, words=[int(c) for c in TAPS])
    bus.put(address=base + 0x10, value=gain(mult=65536, shift=15))
    bus.put(address=base + 0x18, value=period)


def wide(words: np.ndarray) -> np.ndarray:
    """Pairs of words, low first, as signed numbers."""
    w = words.reshape(-1, 2)
    return np.array(
        [(int(h) << 32 | int(low)) - (1 << 64 if h >> 31 else 0) for low, h in w],
        dtype=float,
    )


def test_beams_sums_and_recording(tmp_path: Path) -> None:
    amp = np.array([1.0, 0.6 * np.exp(0.7j), 0.8 * np.exp(-1.9j)])
    t = np.arange(12000)
    air = np.rint(3000 * np.real(amp * np.exp(2j * np.pi * t * 0.21)[:, None])).astype(
        int
    )
    words = []
    for record in (2, 0, 3):
        bus = Bus()
        for band, cycles in ((0, 1), (1, 2)):
            tune(bus=bus, band=band, period=5, cycles=cycles)
            bus.put(address=0x40 * (band + 1) + 0x1C, value=1000)
        # s = antenna 0 + antenna 1, r = antenna 0 without the signal of antenna 1
        null = amp[0] / amp[1]
        w = np.array([1, 0, 1, 0, 0, 0, 1, 0, -null.real, -null.imag, 0, 0]) * 0.5
        bus.table(address=0x4C, words=[round(v * 65536) for v in w])
        bus.put(address=0x18, value=record)
        bus.put(address=0x14, value=0b100011)
        bus.put(address=0x1C, value=1)
        bus.until(sample=8000)
        bus.wait(mask=1)
        bus.get(address=0x1100, count=18)
        bus.put(address=0x1C, value=1 << 2)
        bus.get(address=0x1000)
        bus.get(address=0x58)
        bus.get(address=0x08)
        words.append(bus.run(tmp=tmp_path, params={"HAS": 0b10000001}, adc=air))
        z = pairs(recorded(tmp=tmp_path))
        if record == 2:
            z = z[600:3000].reshape(-1, 3)
            assert abs(z / z[:, :1] - amp / amp[0]).max() < 0.02
            assert abs(np.abs(z[:, 0]) / 12000 - 1).max() < 0.05
        elif record == 0:
            z = z[600:3000].reshape(-1, 2)
            assert abs(np.abs(z[:, 0]) / 6000 - abs(amp[0] + amp[1])).max() < 0.05
            assert abs(z[:, 1]).max() < 150
        else:
            # the other band is tuned beside the signal
            assert abs(z[600:3000]).max() < 100
    for got in words:
        s = wide(got[:18])
        assert abs(s[:3] / s[0] - abs(amp) ** 2).max() < 0.02
        cross = s[3::2] + 1j * s[4::2]
        want = np.array(
            [
                amp[0] * np.conj(amp[1]),
                amp[0] * np.conj(amp[2]),
                amp[1] * np.conj(amp[2]),
            ]
        )
        assert abs(cross / s[0] - want).max() < 0.02
        assert got[18] & 1 == 0
        assert got[19:].tolist() == [5, 0]


def test_filter_that_needs_every_clock_loses_no_sample(tmp_path: Path) -> None:
    """32 taps on 2 lanes take 16 clocks, and 16 clocks are one sample of the band. Behind the 2 / 5 filter of the IF-FDM boards
    the samples do not come evenly."""
    air = np.rint(3000 * np.cos(np.arange(12000))[:, None] * np.ones(3)).astype(int)
    bus = Bus()
    bus.table(address=0x40, words=[32767] * 5)
    bus.table(address=0x44, words=[int(c) for c in TAPS[28:47]])
    bus.table(address=0x48, words=[*(int(c) for c in TAPS), 0])
    bus.put(address=0x50, value=gain(mult=65536, shift=17))
    bus.put(address=0x54, value=gain(mult=65536, shift=17))
    bus.put(address=0x58, value=5)
    bus.put(address=0x14, value=0b010001)
    bus.until(sample=11000)
    bus.get(address=0x08)
    params = {"HAS": 0b00100000, "N_TAPS": 32, "PAR_FIR": 2, "DOWN": 2}
    params |= {"N_DDC": 19, "PAR_DDC": 4, "UP2": 2, "DOWN2": 5, "N_DDC2": 75}
    params |= {"PAR_DDC2": 3}
    assert bus.run(tmp=tmp_path, params=params, adc=air).tolist() == [0]


@pytest.mark.slow
def test_dvbt_reference_for_canceller_and_beamformer(tmp_path: Path) -> None:
    rng = np.random.default_rng(14)
    packets = rng.integers(0, 256, (56, 188))
    packets[:, 0] = 0x47
    data = symbols(
        bits=inner_coder(bits=outer_coder(packets=packets), rate="2/3"), v=6, log2_n=11
    )
    clean = GAIN * dvbt_signal(data=data, useful=2240)
    # echo of 3 samples in all antennas, a weak moving target in antenna 0
    n = np.arange(len(clean))
    amp = np.array([1.0, 0.7 * np.exp(1.1j), 0.5 * np.exp(-0.4j)])
    late = np.r_[np.zeros(3), clean[:-3]]
    target = (
        0.01 * np.r_[np.zeros(40), clean[:-40]] * np.exp(2j * np.pi * n * 150 / 1e7)
    )
    air = clean + 0.2 * np.exp(2j) * late + target
    # to 50 MS/s, 10 MHz up, 14 bits
    spec = np.fft.fft(air)
    half = len(spec) // 2
    fast = np.fft.ifft(np.r_[spec[:half], np.zeros(4 * len(spec)), spec[half:]]) * 5
    level = 6500 / abs(fast).max()
    carrier = fast * np.exp(2j * np.pi * np.arange(len(fast)) / 5) * level
    adc = np.rint(
        np.real(carrier[:, None] * amp) + rng.normal(0, 3, (len(fast), 3))
    ).astype(int)
    lead = np.zeros((500, 3), dtype=int)
    adc = np.r_[lead, adc, np.zeros((20000, 3), dtype=int)]

    k = np.arange(-852, 853)
    whole = 4 * level
    flat = 2048 * 2**14 / (64 * 1.646760258**2 * GAIN * whole)
    cos, sin = twiddles()
    echo = 1 + 0.2 * np.exp(2j) * np.exp(-2j * np.pi * k * 3 / 2240)
    # 100 samples at 10 MS/s are 91.43 at the rate of the receiver, which starts a little early
    echo = echo * np.exp(-2j * np.pi * k * (100 * 32 / 35 - PLACE) / 2048)
    # the band edges come out of the tuner weaker
    droop = (
        np.exp(-2j * np.pi * np.outer(k / 2240 / 5, np.arange(75) - 37)) @ TAPS / 2**17
    )
    bus = Bus()
    tune(bus=bus, band=0, period=5, cycles=1)
    bus.table(address=0xC0, words=[int(c) for c in low_pass(up=32, down=35, count=895)])
    bus.table(address=0xC4, words=[int(c) for c in low_pass(up=35, down=32, count=895)])
    for address, values in (
        (0xC8, cos + 1j * sin),
        (0xCC, np.rint(flat / echo / droop.real)),
    ):
        bus.put(address=0x10, value=0)
        for v in values:
            bus.put(address=0x20, value=int(v.real))
            bus.put(address=address, value=int(v.imag))
    bus.put(address=0xD0, value=gain(mult=32768, shift=15))
    bus.put(address=0xD4, value=gain(mult=32768, shift=15))
    bus.put(address=0xE0, value=2 | 1 << 4 | 1 << 12)
    bus.put(address=0xDC, value=PLACE)
    # canceller: exact solution, blocks of 2520 samples
    bus.put(address=0x14C, value=2520)
    bus.put(address=0x148, value=2 | 1 << 4 | 9 << 16)
    bus.put(address=0x18, value=6)
    bus.put(address=0x14, value=0b110101)
    bus.put(address=0x1C, value=1 << 4)
    bus.until(sample=5 * 2520)
    bus.put(address=0x1C, value=1 << 11)
    # the first blocks hold nothing, no filter can be found from them
    bus.until(sample=6 * 5 * 2520)
    bus.put(address=0x08, value=1 << 17)
    bus.until(sample=len(adc) - 24000)
    bus.get(address=0x08)
    bus.until(sample=len(adc) - 1)
    bus.get(address=0x1000)
    bus.get(address=0x1200, count=16)
    bus.get(address=0x1028, count=2)
    params = {"HAS": 0b11100111, "LOG2_N": 11, "N_TAPS": 16, "PAR_FIR": 2}
    error, status, *got = bus.run(tmp=tmp_path, params=params, adc=adc)
    assert error == 0
    assert status >> 11 & 3 == 3
    assert got[16] > 30
    assert got[17] == 0
    # what a beamformer needs: the size of the signal in each antenna, with the right phase
    s = wide(np.array(got[:16]))
    ratio = (s[0::2] + 1j * s[1::2])[:3]
    assert abs(ratio / ratio[0] - amp).max() < 0.01
    # the canceller finds the direct signal and the echo; the target 40 dB below stays
    e, y = pairs(recorded(tmp=tmp_path)).reshape(-1, 2).T
    part = slice(5040 + 3 * 2520, 5040 + 10 * 2520)
    e, d = e[part], (e + y)[part]
    assert 10 * np.log10(np.mean(abs(d) ** 2) / np.mean(abs(e) ** 2)) > 36
    seen = target[part.start - 5040 - 100 : part.stop - 5040 - 100]
    assert abs(np.vdot(seen, e)) / np.linalg.norm(seen) / np.linalg.norm(e) > 0.8
