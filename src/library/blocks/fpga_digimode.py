from blocks import ldo_1v2, pcm1808_adc, xo_24m576
from netlist_lang import (
    Chain,
    Domain,
    Junction,
    Macro,
    Port,
    Role,
    Rule,
    SubBlock,
    description,
)
from parts.ic_ice40up5k import IC_ICE40UP5K_SG48
from parts.passives import CAP_100N_0402, RES_10K_0402
from parts.supplies import global_

__doc__ = "Companion Lattice iCE40UP5K-SG48 digital-mode FPGA coprocessor."
AIN_I = Port("filtered I baseband")
AIN_Q = Port("filtered Q baseband")
SPI_CS_N = Port("SPI chip select")
SPI_SCK = Port("SPI clock")
SPI_MOSI = Port("SPI MOSI")
SPI_MISO = Port("SPI MISO")
IRQ = Port("FPGA interrupt")
CRESET_B = Port("FPGA reset, low restarts the configuration")
CDONE = Port("FPGA configuration done")
clk_24m = Junction("24.576 MHz clock, 256 times the sample rate")
vcore = Junction("1.2 V FPGA core rail")
i2s_scki = Junction("I2S SCKI")
i2s_bck = Junction("I2S BCK")
i2s_lrck = Junction("I2S LRCK")
i2s_dout = Junction("I2S DOUT")
C1 = CAP_100N_0402("RAIL decoupling")
R1 = RES_10K_0402("CRESET_B pull-up")
R2 = RES_10K_0402("CDONE pull-up")


@description("1.2 V core LDO")
class core_ldo(SubBlock, block=ldo_1v2):
    OUT = vcore


@description("Lattice iCE40UP5K-SG48 FPGA")
class U1(IC_ICE40UP5K_SG48):
    GND = global_.GND.pinout("GND", Role.GND)
    VCCIO_0 = global_.RAIL.pinout("VCCIO_0", Role.PWR)
    SPI_VCCIO1 = global_.RAIL.pinout("SPI_VCCIO1", Role.PWR)
    VCCIO_2 = global_.RAIL.pinout("VCCIO_2", Role.PWR)
    VPP_2V5 = global_.RAIL.pinout("VPP_2V5", Role.PWR)
    VCC = vcore.pinout("VCC", Role.PWR)
    VCCPLL = vcore.pinout("VCCPLL", Role.PWR)
    IOB_35b_SPI_SS = SPI_CS_N.pinout("SPI_CS_N", Role.SIGNAL)
    IOB_34a_SPI_SCK = SPI_SCK.pinout("SPI_SCK", Role.SIGNAL)
    IOB_33b_SPI_SI = SPI_MOSI.pinout("SPI_MOSI", Role.SIGNAL)
    IOB_32a_SPI_SO = SPI_MISO.pinout("SPI_MISO", Role.SIGNAL)
    CRESET = CRESET_B.pinout("CRESET_B", Role.SIGNAL)
    CDONE = CDONE.pinout("CDONE", Role.SIGNAL)
    IOT_37a = IRQ.pinout("IRQ", Role.SIGNAL)
    IOT_36b = clk_24m.pinout("CLK", Role.SIGNAL)
    IOT_39a = i2s_scki.pinout("I2S_SCKI", Role.SIGNAL)
    IOT_38b = i2s_bck.pinout("I2S_BCK", Role.SIGNAL)
    IOT_41a = i2s_lrck.pinout("I2S_LRCK", Role.SIGNAL)
    IOT_42b = i2s_dout.pinout("I2S_DOUT", Role.SIGNAL)
    IOT_43a = global_.NC
    IOT_44b = global_.NC
    IOT_46b_G0 = global_.NC
    IOT_48b = global_.NC
    IOT_45a_G1 = global_.NC
    IOT_50b = global_.NC
    RGB0 = global_.NC
    RGB1 = global_.NC
    RGB2 = global_.NC
    IOT_51a = global_.NC
    IOT_49a = global_.NC
    IOB_13b = global_.NC
    IOB_16a = global_.NC
    IOB_18a = global_.NC
    IOB_20a = global_.NC
    IOB_22a = global_.NC
    IOB_24a = global_.NC
    IOB_31b = global_.NC
    IOB_29b = global_.NC
    IOB_25b_G3 = global_.NC
    IOB_23b = global_.NC
    IOB_6a = global_.NC
    IOB_9b = global_.NC
    IOB_8a = global_.NC
    IOB_3b_G6 = global_.NC
    IOB_5b = global_.NC
    IOB_0a = global_.NC
    IOB_2a = global_.NC
    IOB_4a = global_.NC


@description("24.576 MHz oscillator")
class xo(SubBlock, block=xo_24m576):
    CLK = clk_24m


place_xo = Rule(applies_to=(xo.xo_grp,), max_mm={U1: 10.0})
dec1 = Chain("RAIL decoupling", global_.RAIL - C1 - global_.GND)
pu_rst = Chain("CRESET_B pull-up", global_.RAIL - R1 - CRESET_B)
pu_done = Chain("CDONE pull-up", global_.RAIL - R2 - CDONE)


@description("stereo 24-bit I2S I/Q ADC")
class adc(SubBlock, block=pcm1808_adc):
    VINL = AIN_I
    VINR = AIN_Q
    SCKI = i2s_scki
    BCK = i2s_bck
    LRCK = i2s_lrck
    DOUT = i2s_dout


fpga_grp = Macro(
    adc.adc_grp,
    xo.xo_grp,
    U1,
    C1,
    R1,
    R2,
    core_ldo.U1,
    core_ldo.C1,
    core_ldo.C2,
    core_ldo.C3,
    domain=Domain.DIGITAL,
    emit=(Domain.DIGITAL,),
    cluster="MCU_BLE",
)
place_fpga = Rule(applies_to=(fpga_grp,), attracted_to="N", weight=20.0)
