"""The receive gain switch: 10 dB less on both channels, the same filter with either gain, full gain while the processor starts."""

import numpy as np
import pytest
import test_wide_receive as receive

SWITCH = "74LVC2G66"
CONTROL = {"trx_v4_usb5v": "PB2", "trx_v4_fpga": "PA1"}
WIRING = receive.wiring
FREQS = [1e3, 2.7e3, 20e3, 40e3, 188e3]


def closed(board: str) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """The wiring with the switches on: the two nets of each switch are one."""
    values, pins = WIRING(board)
    joined = {
        p[f"{n}Y"]: p[f"{n}Z"]
        for ref, p in pins.items()
        if values[ref].startswith(SWITCH)
        for n in (1, 2)
    }
    return values, {
        ref: {pad: joined.get(net, net) for pad, net in p.items()}
        for ref, p in pins.items()
    }


def level(*, board: str, channel: str) -> np.ndarray:
    return 20 * np.log10(
        abs(receive.response(board=board, channel=channel, freqs=FREQS))
    )


@pytest.mark.parametrize("board", CONTROL)
@pytest.mark.parametrize("channel", ["i", "q"])
def test_switch_takes_10_db_and_keeps_the_filter(
    monkeypatch: pytest.MonkeyPatch, board: str, channel: str
) -> None:
    full = level(board=board, channel=channel)
    monkeypatch.setattr(receive, "wiring", closed)
    low = level(board=board, channel=channel)
    assert abs(full[0] - low[0] - 10) < 0.2
    # one correction of the waterfall serves both gains
    assert abs((full - full[0]) - (low - low[0]))[:4].max() < 0.2
    assert low[4] - low[0] < -66.5


@pytest.mark.parametrize("board", CONTROL)
def test_one_line_switches_both_channels_and_rests_low(board: str) -> None:
    values, pins = WIRING(board)
    line = receive.processor(board)[CONTROL[board]]
    switches = [p for r, p in pins.items() if values[r].startswith(SWITCH)]
    assert [p[e] for p in switches for e in ("1E", "2E")] == [line] * 4
    assert any(
        r[0] == "R" and set(p.values()) == {line, "GND"} for r, p in pins.items()
    )
