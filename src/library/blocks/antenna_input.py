from blocks.antenna_port import J1
from netlist_lang import Rule

__doc__ = "antenna_port at the left edge of the board."

place_ant = Rule(applies_to=(J1,), edge="W")
