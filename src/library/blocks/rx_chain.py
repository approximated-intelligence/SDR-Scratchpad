from blocks import iq_mixer, rx_match
from netlist_lang import Domain, Macro, Port, Rule, SubBlock, description

__doc__ = "Receiver: impedance transformer, then the I/Q mixer with its baseband chain"
IN = Port("RX tap from the T/R switch")
LO0 = Port("LO 0 degrees from the PLL")
LO90 = Port("LO 90 degrees from the PLL")
OUT_I = Port("filtered I baseband, to the MCU ADC")
OUT_Q = Port("filtered Q baseband, to the MCU ADC")
RX_GAIN = Port("receive gain: high takes 10 dB away")


@description("impedance transformer")
class match(SubBlock, block=rx_match):
    IN = IN


@description("I/Q mixer and baseband")
class mixer(SubBlock, block=iq_mixer):
    RF = match.OUT
    LO0 = LO0
    LO90 = LO90
    OUT_I = OUT_I
    OUT_Q = OUT_Q
    RX_GAIN = RX_GAIN


rx_chain = Macro(
    match.rx_bpf,
    mixer.rx_tayloe,
    mixer.rx_aa,
    domain=Domain.HF,
    susceptible=(Domain.SWITCHING, Domain.DIGITAL, Domain.UHF),
    cluster="RF_Analog",
)
place_rx_tayloe = Rule(applies_to=(mixer.rx_tayloe,), west_of=match.rx_bpf, priority=2)
