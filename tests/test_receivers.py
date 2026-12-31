"""Wiring the datasheets ask for on the boards, and what the receivers with three and four antennas share."""

import re
from fnmatch import fnmatchcase
from pathlib import Path

import pytest
from lib_loader import load_library
from ssot import _load_raw, load_design
from verify_lcsc_bom import check_spec_match

SRC = Path(__file__).resolve().parent.parent / "src"
FAMILIES = ("rx_node_digital", "rx_node_if_fdm")
RECEIVERS = {
    name: load_design(SRC / name / "board.py")
    for name in (*(f"{f}_{n}" for f in FAMILIES for n in (3, 4)), "rx_robust_3")
}
PLANES = {"GND", "V3V3"}


def pins_of(board: dict, value: str) -> list[dict[str, str]]:
    """Pin name -> net, for every part with that value."""
    refs = {r: {} for r, p in board["parts"].items() if p["value"] == value}
    for net, pins in board["nets"].items():
        for pin in pins:
            ref, _, rest = pin.partition(".")
            name = rest.partition("(")[2].removesuffix(")")
            if ref in refs and name:
                refs[ref][name] = net
    return list(refs.values())


def between(board: dict, a: str, b: str) -> list[str]:
    """The values of the parts that sit across two nets."""
    refs = [{pin.partition(".")[0] for pin in board["nets"][n]} for n in (a, b)]
    return [str(board["parts"][r]["value"]) for r in refs[0] & refs[1] if r[0] in "RLC"]


@pytest.mark.parametrize("count", [3, 4])
def test_if_fdm_attenuator_sits_in_front_of_the_first_amplifier(count: int) -> None:
    """Antenna connector, attenuator, one capacitor, amplifier."""
    board = RECEIVERS[f"rx_node_if_fdm_{count}"]
    antennas = {pads["In"] for pads in pins_of(board, "U.FL-R-SMT-1")}
    first = [
        pads["RF2"] for pads in pins_of(board, "PE4312C-Z") if pads["RF1"] in antennas
    ]
    amplifiers = [pads["RF In"] for pads in pins_of(board, "SPF5043Z")]
    assert len(first) == count
    assert len(pins_of(board, "PE4312C-Z")) == 5 * count
    assert sum(len(between(board, a, b)) for a in first for b in amplifiers) == count
    assert not any(between(board, a, b) for a in antennas for b in amplifiers)


@pytest.mark.parametrize("count", [3, 4])
def test_if_fdm_converters_follow_the_datasheet(count: int) -> None:
    board = RECEIVERS[f"rx_node_if_fdm_{count}"]
    adcs = pins_of(board, "ADS4145IRGZR")
    assert len(adcs) == count
    for adc in adcs:
        pairs = [n[:-1] for n in adc if re.fullmatch(r"D\d+_\d+_P|CLKOUTP", n)]
        assert len(pairs) == 8
        for pair in pairs:
            assert between(board, adc[f"{pair}P"], adc[f"{pair}M"]) == ["100R 1%"]
        for pin in ("INP", "INM"):
            assert between(board, adc["VCM"], adc[pin]) == ["24.9R 1%"]
        assert adc["RESET"] == adc["SEN"] == adc["OE"]
        assert adc["SCLK"] == adc["SDATA"] == adc["DFS"] == "GND"


@pytest.mark.parametrize("count", [3, 4])
def test_both_mixer_outputs_have_their_choke_to_the_supply(count: int) -> None:
    board = RECEIVERS[f"rx_node_if_fdm_{count}"]
    mixers = pins_of(board, "LTC5562IUC#TRMPBF")
    assert len(mixers) == 4 * count
    supplies = {n for n in board["nets"] if n.endswith("/ldo/OUT")}
    for mixer in mixers:
        for pin in ("OUT+", "OUT-"):
            fed = [n for n in supplies if between(board, mixer[pin], n) == ["560nH"]]
            assert len(fed) == 1, (mixer[pin], fed)


@pytest.mark.parametrize("family", FAMILIES)
def test_boards_with_three_and_four_antennas_share_the_zynq_pins(family: str) -> None:
    three, four = (
        pins_of(RECEIVERS[f"{family}_{n}"], "XC7Z020-1CLG400C") for n in (3, 4)
    )
    assert len(three) == len(four) == 1
    leaf = [{p: n.rsplit("/", 1)[-1] for p, n in b[0].items()} for b in (three, four)]
    assert leaf[0]
    moved = {p for p, n in leaf[0].items() if leaf[1].get(p, n) != n}
    assert not {
        p for p in moved if not re.match(r"ADC4_|D[34]_|DCO[34]|OR[34]|SDO", leaf[0][p])
    }


def test_every_name_in_the_shared_board_data_is_used() -> None:
    raw = _load_raw(design_path=SRC / "rx_node_digital_3" / "board.py")
    names = [*raw["board"]["crossings"]]
    names += [n for c in raw["net_classes"].values() for n in c["nets"]]
    nets = {n for board in RECEIVERS.values() for n in board["_net_names"]}
    assert not [p for p in names if not any(fnmatchcase(n, p) for n in nets)]
    for board in RECEIVERS.values():
        refs = [r for e in board["exceptions"].values() for r in e["applies_to"]]
        assert not set(refs) - set(board["parts"])


@pytest.mark.parametrize("name", RECEIVERS)
def test_receiver_parts_have_a_side_and_side_changes_are_declared(name: str) -> None:
    board = RECEIVERS[name]
    sides = board["_resolved_sides"]
    assert not set(board["parts"]) - set(sides)
    both = {
        n
        for n, pins in board["nets"].items()
        if len({sides[p.partition(".")[0]] for p in pins}) > 1
    }
    assert not both - set(board["board"]["crossings"]) - PLANES
    classed = [n for c in board["net_classes"].values() for n in c["nets"]]
    assert len(classed) == len(set(classed))


@pytest.mark.parametrize("name", RECEIVERS)
def test_data_clocks_enter_the_zynq_on_clock_capable_pins(name: str) -> None:
    """A clock needs the P side of an SRCC or MRCC pair, also when it is single-ended."""
    board = RECEIVERS[name]
    (zynq,) = pins_of(board, "XC7Z020-1CLG400C")
    clocks = {
        pin: net
        for pin, net in zynq.items()
        if re.search(r"/(ADC\d_)?DCO(\d|_P)$|/USB3_CLK$", net)
        and len(board["nets"][net]) > 1
    }
    channels = {b.split("/")[0] for b in board["_block_of"].values() if b[:2] == "ch"}
    assert len(clocks) == len(channels) + 1, clocks
    assert all(re.search(r"_L\d+P_.*[SM]RCC", pin) for pin in clocks), clocks


def test_mcu_can_load_the_fpga() -> None:
    board = load_design(SRC / "trx_v4_fpga" / "board.py")
    nets = [
        {p.partition("(")[2].rstrip(")") for p in pins}
        for pins in board["nets"].values()
    ]
    for mcu, fpga in (
        ("PB3", "IOB_34a_SPI_SCK"),
        ("PB4", "IOB_32a_SPI_SO"),
        ("PB5", "IOB_33b_SPI_SI"),
        ("PB12", "IOB_35b_SPI_SS"),
        ("PB13", "~{CRESET}"),
        ("PB2", "CDONE"),
    ):
        assert any({mcu, fpga} <= pins for pins in nets), (mcu, fpga)


def test_a_capacitor_of_another_value_is_reported() -> None:
    info = {
        "category": "Capacitors",
        "package": "0402",
        "attributes": '{"Capacitance": "100pF"}',
    }
    footprint = "Capacitor_SMD:C_0402_1005Metric"
    assert check_spec_match(comment="100nF", fp=footprint, info=info)
    assert not check_spec_match(comment="100pF", fp=footprint, info=info)


def test_blocks_that_extend_each_other_are_refused(tmp_path: Path) -> None:
    (tmp_path / "blocks").mkdir()
    (tmp_path / "parts").symlink_to(SRC / "library" / "parts")
    for one, two in (("a", "b"), ("b", "a")):
        text = f"from blocks.{two} import X\n"
        (tmp_path / "blocks" / f"{one}.py").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="extend each other"):
        load_library(lib_dir=tmp_path)


@pytest.mark.parametrize("count", [3, 4])
def test_every_attenuator_step_of_if_fdm_is_controlled(count: int) -> None:
    """Six steps for each attenuator, each on its own output of a latch."""
    board = RECEIVERS[f"rx_node_if_fdm_{count}"]
    outputs = {
        net
        for pads in pins_of(board, "74HC595PW")
        for pin, net in pads.items()
        if re.fullmatch(r"Q[A-H]", pin)
    }
    steps = [
        pads[f"C{n}"]
        for pads in pins_of(board, "PE4312C-Z")
        for n in ("0.5", 1, 2, 4, 8, 16)
    ]
    assert len(steps) >= 24 * count
    assert len(set(steps)) == len(steps)
    assert set(steps) <= outputs
