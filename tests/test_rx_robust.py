"""Receivers with an analog null, and what every receiver layout has to keep."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from link_library import link_design
from ssot import load_design, plane_areas, schema_views

SRC = Path(__file__).resolve().parent.parent / "src"
TWO = "rx_robust_3 with rx_robust_two_antennas"
# board -> latch bits in the control chain, 8 per 74HC595
BITS = {"rx_robust_3": 144, TWO: 96}


def with_assembly(*, name: str, assembly: str, tmp: Path) -> dict:
    """The board as someone gets it who adds the assembly to its extends."""
    design = tmp / name / "board.py"
    design.parent.mkdir()
    text = (SRC / name / "board.py").read_text(encoding="utf-8")
    text, n = re.subn(r"(extends = \[.*?)\]", rf'\1, "{assembly}"]', text)
    assert n == 1
    design.write_text(text, encoding="utf-8")
    link_design(design=design, lib_dir=SRC / "library")
    return load_design(design)


def all_boards() -> dict[str, dict]:
    with TemporaryDirectory() as tmp:
        two = with_assembly(
            name="rx_robust_3", assembly="rx_robust_two_antennas", tmp=Path(tmp)
        )
    names = ("rx_robust_3", "rx_node_digital_3")
    return {TWO: two} | {n: load_design(SRC / n / "board.py") for n in names}


BOARDS = all_boards()


def fitted(board: dict) -> dict[str, dict[str, str]]:
    """Pad -> net of every part that is fitted."""
    out = {r: {} for r, p in board["parts"].items() if not p.get("dnp")}
    for net, pins in board["nets"].items():
        for pin in pins:
            ref, _, rest = pin.partition(".")
            if ref in out:
                out[ref][rest.partition("(")[0]] = net
    return out


def check_control_chain(*, board: dict, want: int) -> None:
    """All latches lie in one chain from the Zynq back to it, also when parts are left out."""
    parts = fitted(board)
    links = {
        ref: set(p.values())
        for ref, p in parts.items()
        if board["parts"][ref]["value"] == "0R"
    }
    latches = {
        p["14"]: p["9"]
        for ref, p in parts.items()
        if board["parts"][ref]["value"] == "74HC595PW"
    }
    starts = [n for n in latches if n not in latches.values()]
    net, bits, used = next(n for n in starts if n.endswith("/ANT_SDI")), 0, set()
    while True:
        if net in latches:
            net, bits = latches.pop(net), bits + 8
            continue
        link = next((r for r, n in links.items() if net in n and r not in used), None)
        if link is None:
            break
        used.add(link)
        (net,) = links[link] - {net}
    zynq = next(
        r for r, p in board["parts"].items() if p["value"].startswith("XC7Z020")
    )
    assert not latches, "latches outside the chain"
    assert bits == want
    assert net in parts[zynq].values(), net


def check_open_nets(*, board: dict) -> None:
    """No resistor, capacitor or coil is fitted with one end in the air."""
    parts = fitted(board)
    count: dict[str, int] = {}
    for pads in parts.values():
        for net in set(pads.values()):
            count[net] = count.get(net, 0) + 1
    # references for synthesizers 3 and 4, which only the if_fdm boards have
    count |= dict.fromkeys(("/clock/LO3_REF", "/clock/LO4_REF"), 0)
    open_ends = {
        ref
        for ref, pads in parts.items()
        if re.match(r"[RCL]\d", ref) and any(count[n] == 1 for n in pads.values())
    }
    assert not open_ends


@pytest.mark.parametrize("name", BITS)
def test_control_chain_is_closed(name: str) -> None:
    check_control_chain(board=BOARDS[name], want=BITS[name])


@pytest.mark.parametrize("name", BITS)
def test_no_fitted_part_hangs_on_an_open_net(name: str) -> None:
    check_open_nets(board=BOARDS[name])


def nets_of(*, board: dict, block: str) -> set[str]:
    """The nets that the parts of a block and of the blocks in it touch, without the supplies."""
    refs = {r for r, b in board["_block_of"].items() if f"{b}/".startswith(f"{block}/")}
    return {
        net
        for net, pins in board["nets"].items()
        if net.startswith("/") and any(p.split(".")[0] in refs for p in pins)
    }


def test_only_passive_parts_in_front_of_the_combiners() -> None:
    """Strong signals meet the first amplifier behind a combiner."""
    board = BOARDS["rx_robust_3"]
    values = {
        block: {
            p["value"]
            for r, p in board["parts"].items()
            if re.fullmatch(block, board["_block_of"][r]) and r[0] in "UQ"
        }
        for block in ("front/[ab]/lna", "front/(ant.|./path.)(/.*)?")
    }
    amplifier, before = values.values()
    assert len(amplifier) == 1
    assert not amplifier & before


def test_the_two_outputs_share_only_the_antennas() -> None:
    """Every antenna reaches both outputs, and each output has its own weights, amplifier and channels."""
    board = BOARDS["rx_robust_3"]
    a, b = (nets_of(board=board, block=f"front/{o}") for o in "ab")
    control = {"/ANT_SCK", "/ANT_LATCH", "/OE_N"}
    shared = {n for n in a & b if not n.endswith(tuple(control))}
    assert shared == {"/front/a/SDO"}
    for n in (1, 2, 3):
        antenna = nets_of(board=board, block=f"front/ant{n}")
        assert len(antenna & a) == len(antenna & b) == 1
    for output, channels in ((a, "12"), (b, "34")):
        assert {n for n in output if n.endswith("/RF")} == {
            f"/ch{c}/RF" for c in channels
        }


def test_each_output_has_its_own_first_oscillator() -> None:
    board = BOARDS["rx_robust_3"]
    near = {n: set() for n in board["nets"]}
    for ref, pads in fitted(board).items():
        if ref[0] == "R" and len(pads) == 2:
            a, b = pads.values()
            near[a].add(b)
            near[b].add(a)
    lo1 = [near[f"/ch{n}/LO1"] for n in (1, 2, 3, 4)]
    assert lo1[0] == lo1[1] and lo1[2] == lo1[3] and not lo1[0] & lo1[2]


def test_two_antennas_use_the_same_copper() -> None:
    a, b = BOARDS["rx_robust_3"], BOARDS[TWO]
    assert a["nets"] == b["nets"]
    assert a["_resolved_sides"] == b["_resolved_sides"]
    assert {r: p["footprint"] for r, p in a["parts"].items()} == {
        r: p["footprint"] for r, p in b["parts"].items()
    }


def test_strips_reach_every_part_of_a_channel() -> None:
    """A path pattern in a rule stands for the parts below it, and only for these."""
    board = BOARDS["rx_robust_3"]
    channel = {r for r, b in board["_block_of"].items() if b.split("/")[0] == "ch2"}
    assert len(channel) > 80
    assert set(board["rules"]["strip_channel_2"]["applies_to"]) == channel


def test_parts_belong_to_the_ic_of_their_own_block() -> None:
    """The placer must not pull all parts of a receiver channel to one IC."""
    autoplace = pytest.importorskip("autoplace_pcbnew")
    board = BOARDS["rx_node_digital_3"]
    blocks = board["_block_of"]
    edges = autoplace.block_cohesion_edges(
        raw=board,
        star=board["rules"]["default_placement"],
        ic_set={r for r in board["parts"] if r.startswith("U")},
        valid_refs=set(board["parts"]),
    )
    assert all(blocks[a] == blocks[b] for a, b, _ in edges)
    hubs = {a for a, b, _ in edges if blocks[a] == "soc"}
    assert [board["parts"][h]["value"][:7] for h in hubs] == ["XC7Z020"]


def check_ground(*, name: str, board: dict) -> None:
    """On inner layer 2 the 3.3 V rail stays under the digital side, ground lies under RF, clock and
    converters, and the converter balls of the Zynq point to the converters."""
    autoplace = pytest.importorskip("autoplace_pcbnew")
    path = SRC / name / "board.py"
    (_, _, ground_end), (_, rail_start, _) = plane_areas(
        ldef=board["board"]["layer"]["In2.Cu"], x0=10.0, x1=170.0, inset_mm=0.25
    )
    spans = {
        ref: {axis: (lo, hi) for axis, lo, hi in box}
        for ref, box in autoplace.extract_boxes(path, set(board["parts"])).items()
    }
    blocks = board["_block_of"]
    quiet = {r for r, b in blocks.items() if re.match(r"ch\d|adc\d|front|clock|lo", b)}
    noisy = {r for r, b in blocks.items() if re.match(r"power/b\d|usb|bridge", b)}
    assert max(spans[r][0][1] for r in quiet) < ground_end
    assert min(spans[r][0][0] for r in noisy) > rail_start
    assert (
        min(spans[r][0][0] for r in noisy if blocks[r].startswith("power"))
        >= max(spans[r][0][1] for r in quiet) + 15
    )
    zynq = next(
        r for r, p in board["parts"].items() if p["value"].startswith("XC7Z020")
    )
    _, rots, _ = autoplace.extract_rule_maps(schema_views(board))
    assert rots[zynq] == (180.0,)


@pytest.mark.parametrize("name", ["rx_node_digital_3", "rx_robust_3"])
def test_ground_lies_under_the_quiet_side(name: str) -> None:
    check_ground(name=name, board=BOARDS[name])


def test_a_board_adds_to_the_lists_of_the_shared_settings() -> None:
    """The nets of the third oscillator stand in the settings of the only board that has it."""
    own, shared = BOARDS["rx_robust_3"], BOARDS["rx_node_digital_3"]
    for board, count in ((own, 3), (shared, 0)):
        patterns = [
            *board["board"]["crossings"],
            *(n for c in board["net_classes"].values() for n in c["nets"]),
        ]
        assert (
            sum(n in ("/lo3/LE", "/lo3/OUT", "/lo3/ldo/OUT") for n in set(patterns))
            == count
        )
