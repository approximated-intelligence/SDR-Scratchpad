"""Pin files of the FPGA tops from the board descriptions: which net is on which ball, and at which voltage.

Run it after a change of a board: uv run python3 tools/gen_fpga_pins.py
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
BLOCKS = ROOT / "src/library/blocks"
DESIGNS = ROOT / "src"
OUT = ROOT / "rtl/board"
# board -> chip block, number of antennas
RECEIVERS = MappingProxyType(
    {
        "rx_node_digital_3": ("zynq_soc.py", 3),
        "rx_node_digital_4": ("zynq_soc.py", 4),
        "rx_node_if_fdm_3": ("zynq_soc_if_fdm.py", 3),
        "rx_node_if_fdm_4": ("zynq_soc_if_fdm.py", 4),
    }
)
# block with the iCE40 of the transceivers
TRANSCEIVER = "fpga_digimode.py"
# pads of the iCE40UP5K in the SG48 package that the board uses
PADS = MappingProxyType(
    {
        "IOB_32a_SPI_SO": 14,
        "IOB_33b_SPI_SI": 17,
        "IOB_34a_SPI_SCK": 15,
        "IOB_35b_SPI_SS": 16,
        "IOT_36b": 25,
        "IOT_37a": 23,
        "IOT_38b": 27,
        "IOT_39a": 26,
        "IOT_41a": 28,
        "IOT_42b": 31,
    }
)
CONTROL = (
    "rf_sck",
    "rf_sdi",
    "rf_sdo",
    "rf_latch",
    "rf_oe_n",
    "usb_sck",
    "usb_cs_n",
    "usb_mosi",
    "usb_miso",
    "usb_tx",
    "usb_rx",
    "ext10m",
    "pps",
    "dco1",
)
XDC = """# {board}: written by tools/gen_fpga_pins.py from src/library/blocks/{block}, do not edit
{pins}
# converter clock, processor bus clock; the blocks that cross between the clocks take care of themselves
create_clock -name dco -period {period} [get_ports {clock}]
create_clock -name fclk -period 10.0 [get_pins u_shell/u_ps/FCLKCLK[0]]
set_clock_groups -asynchronous -group [get_clocks dco] -group [get_clocks fclk] -group [get_clocks -of_objects [get_pins u_mmcm/CLKOUT0]]
{timing}
set_false_path -to [get_ports {{{slow_out}}}]
set_false_path -from [get_ports {{{slow_in}}}]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
# some nets lie on a second ball, and the balls of the USB 3.0 bridge are wired
set_property BITSTREAM.CONFIG.UNUSEDPIN PULLNONE [current_design]
"""
# AD9251: the data change with the falling edge of DCO
DIGITAL = """set_input_delay -clock dco -clock_fall -max 1.0 [get_ports {d[*]}]
set_input_delay -clock dco -clock_fall -min -1.0 [get_ports {d[*]}]"""
# ADS4145: valid from 2.3 ns before to 0.35 ns after both edges; the delay cells are set at run time, so the tool cannot check the inputs
LVDS = """set_false_path -from [get_ports {d_p[*] d_m[*]}]"""


def wiring(*, path: Path) -> dict[str, str]:
    """Ball name -> net name of the chip, which is the part with the most pins in the block."""
    parts = (
        n
        for n in ast.parse(path.read_text(encoding="utf-8")).body
        if isinstance(n, ast.ClassDef)
    )
    chip = max(parts, key=lambda n: len(n.body))
    found = {}
    for item in chip.body:
        if (
            isinstance(item, ast.Assign)
            and isinstance(item.value, ast.Call)
            and isinstance(item.value.func, ast.Attribute)
        ):
            net = item.value.func.value
            found[ast.unparse(item.targets[0])] = (
                net.attr if isinstance(net, ast.Attribute) else ast.unparse(net)
            )
    return found


def volts(*, rail: str) -> str:
    """Voltage of a supply net as Vivado writes it: V3V3 is 33, V1V8 is 18."""
    m = re.fullmatch(r"V(\d)V(\d)", rail)
    if not m:
        raise ValueError(f"no voltage in the name of the supply net {rail!r}")
    return m[1] + m[2]


def port(*, net: str, antennas: int) -> str | None:
    """Name of a board net in the top, None for a net that it does not use."""
    channel = re.match(r"(?:D|ADC)(\d+)_", net)
    if channel and int(channel[1]) > antennas:
        return None
    if m := re.fullmatch(r"D(\d+)_(\d+)", net):
        return f"d[{14 * (int(m[1]) - 1) + int(m[2])}]"
    if m := re.fullmatch(r"ADC(\d+)_D(\d+)_\d+_([PM])", net):
        return f"d_{m[3].lower()}[{7 * (int(m[1]) - 1) + int(m[2]) // 2}]"
    if m := re.fullmatch(r"(LE|LOCK|LED)(\d)", net):
        return f"{m[1].lower()}[{m[2]}]"
    name = net.lower()
    return name if name in {*CONTROL, "adc1_dco_p", "adc1_dco_m"} else None


def natural(name: str) -> list[object]:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def receiver(*, board: str, block: str, antennas: int) -> str:
    wires = wiring(path=BLOCKS / block)
    balls: dict[str, tuple[str, str]] = {}
    for pin, net in wires.items():
        name, ball = (
            port(net=net, antennas=antennas),
            re.fullmatch(r"B(\d+)_(\w+)", pin),
        )
        # a net on two banks is taken from bank 35, where its clock is on a clock pin
        if name and ball and (name not in balls or ball[1] == "35"):
            balls[name] = (ball[1], ball[2])
    lines = []
    for name in sorted(balls, key=natural):
        bank, ball = balls[name]
        bank_volts = volts(rail=wires[f"VCCO_{bank}"])
        lvds = name.startswith(("d_", "adc1_dco"))
        # LVDS inputs work at any bank voltage, their termination in the chip only at 2.5 V
        standard = "LVDS_25" if lvds else f"LVCMOS{bank_volts}"
        term = " DIFF_TERM TRUE" if lvds and bank_volts == "25" else ""
        lines.append(
            f"set_property -dict {{PACKAGE_PIN {ball} IOSTANDARD {standard}{term}}} [get_ports {{{name}}}]"
        )
    fast = "adc1_dco_p" in balls
    return XDC.format(
        board=board,
        block=block,
        pins="\n".join(lines),
        period="8.0" if fast else "20.0",
        clock="adc1_dco_p" if fast else "dco1",
        timing=LVDS if fast else DIGITAL,
        slow_out="rf_sck rf_sdi rf_latch rf_oe_n le[*] led[*] usb_miso usb_tx",
        slow_in="rf_sdo lock[*] usb_sck usb_cs_n usb_mosi usb_rx ext10m pps",
    )


def transceiver(*, board: str) -> str:
    rename = {"clk_24m": "clk"}
    lines = [
        f"set_io {rename.get(net, net.lower())} {PADS[pad]}"
        for pad, net in wiring(path=BLOCKS / TRANSCEIVER).items()
        if pad.startswith("IO")
    ]
    head = f"# {board}: written by tools/gen_fpga_pins.py from src/library/blocks/{TRANSCEIVER}, do not edit"
    return "\n".join([head, *sorted(lines), "set_frequency clk 24.576", ""])


def files() -> dict[Path, str]:
    """Pin files of all boards whose block has the pins of every channel."""
    made = {}
    # every design that links the block with the iCE40
    for link in sorted(DESIGNS.glob(f"*/blocks/{TRANSCEIVER}")):
        board = link.parents[1].name
        if board != BLOCKS.parent.name:
            made[OUT / f"{board}.pcf"] = transceiver(board=board)
    for board, (block, antennas) in RECEIVERS.items():
        nets = set(wiring(path=BLOCKS / block).values())
        if nets & {f"D{antennas}_0", f"ADC{antennas}_D0_1_P"}:
            made[OUT / f"{board}.xdc"] = receiver(
                board=board, block=block, antennas=antennas
            )
    return made


if __name__ == "__main__":
    for path, text in files().items():
        path.write_text(text)
        print(path.relative_to(ROOT), flush=True)
