from blocks import antenna_port, band_filter_uhf, splitter_2
from netlist_lang import Junction, Port, SubBlock, description

__doc__ = "One antenna for two outputs: connector, band filter, splitter. All parts are passive."
OUT_A = Port("to output a")
OUT_B = Port("to output b")
ant = Junction("antenna signal")
filt = Junction("after the band filter")


@description("connector and protection")
class input(SubBlock, block=antenna_port):
    OUT = ant


@description("band filter")
class band(SubBlock, block=band_filter_uhf):
    IN = ant
    OUT = filt


@description("one half for each output")
class split(SubBlock, block=splitter_2):
    IN = filt
    OUT_A = OUT_A
    OUT_B = OUT_B
