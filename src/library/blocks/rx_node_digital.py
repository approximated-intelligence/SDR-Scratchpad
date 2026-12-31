from blocks import channel_2, front_digital_3
from blocks.rx_node import ch1, ch2, clock, ctl, lo, soc
from netlist_lang import Chain, SubBlock, description
from parts.supplies import global_

__doc__ = "What the digital beamforming receivers with three and four antennas share. A board uses one of the blocks that extend it."


@description("antennas up to the first amplifier")
class front(SubBlock, block=front_digital_3):
    SDI = ctl.ANT_SDI
    SCK = ctl.ANT_SCK
    LATCH = ctl.ANT_LATCH
    OE_N = soc.RF_OE_N


@description("receiver channel 3")
class ch3(SubBlock, block=channel_2):
    SDI = ch2.SDO
    SCK = ctl.CH_SCK
    LATCH = ctl.CH_LATCH
    OE_N = soc.RF_OE_N
    LO1 = lo.LO1_3
    LO2 = lo.LO2_3
    RF = front.CH3


control_data_to_channel_1 = Chain("control data to channel 1", front.SDO - ch1.SDI)
signal_to_channel_1 = Chain("signal to channel 1", front.CH1 - ch1.RF)
signal_to_channel_2 = Chain("signal to channel 2", front.CH2 - ch2.RF)
nc_lo3_ref = Chain("no third synthesizer", clock.LO3_REF - global_.NC)
nc_le3 = Chain("no third synthesizer", soc.LE3 - global_.NC)
nc_lock3 = Chain("no third synthesizer", soc.LOCK3 - global_.NC)
