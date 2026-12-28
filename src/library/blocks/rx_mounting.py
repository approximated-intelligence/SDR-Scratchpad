from netlist_lang import Rule
from parts.passives import MH_M3

__doc__ = "Four M3 holes."
H1 = MH_M3("M3")
H2 = MH_M3("M3")
H3 = MH_M3("M3")
H4 = MH_M3("M3")
place_h1 = Rule(applies_to=(H1,), at="NW", inset_mm=3.5, side="top", search_mm=0.0)
place_h2 = Rule(applies_to=(H2,), at="NE", inset_mm=3.5, side="top", search_mm=0.0)
place_h3 = Rule(applies_to=(H3,), at="SW", inset_mm=3.5, side="top", search_mm=0.0)
place_h4 = Rule(applies_to=(H4,), at="SE", inset_mm=3.5, side="top", search_mm=0.0)
