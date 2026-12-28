from netlist_lang import NoConnect, Supply


class global_:
    GND = Supply("Ground: the reference plane and every pin tied to it.", voltage="0 V")
    RAIL = Supply("3.1 V logic and analog rail from the 3V1 buck.", voltage="3.1 V")
    VBUS_PROT = Supply(
        "USB VBUS after the eFuse.", voltage="5 V (USB VBUS after the eFuse)"
    )
    VPA = Supply(
        "PA drain supply from the envelope buck.",
        voltage="variable, set by PWM_ENV through the envelope buck",
    )
    VPA_RF = Supply(
        "PA drain-choke feed: VPA after the VHF ferrite bead, decoupled with 100 nF and 1 nF C0G at the choke.",
        voltage="VPA less the bead drop (about 20 mV at 0.6 A)",
    )
    QUIET = Supply(
        "3.0 V low-noise rail from the quiet LDO: clock generator and TCXO.",
        voltage="3.0 V",
    )
    ANALOG = Supply(
        "3.0 V low-noise analog rail from the analog LDO: VDDA, Tayloe mixer, IQ amps, mic bias.",
        voltage="3.0 V",
    )
    AUX5 = Supply(
        "5 V aux rail from the 5 V LDO: quiet LDO input, gate driver, display, USB ESD reference.",
        voltage="5 V",
    )
    NC = NoConnect(
        "No connection: each pin connected to NC stays on its own (KiCad unconnected-(REF-PadN))."
    )

    V5USB = Supply("USB 5 V behind the eFuse.", voltage="4.5-5.5 V")

    V3V6 = Supply("Intermediate rail for the 3.3 V and 1.8 V LDOs.", voltage="3.6 V")

    V3V3 = Supply("Digital 3.3 V: Zynq I/O banks, flash, USB bridge.", voltage="3.3 V")

    V1V8 = Supply("Zynq auxiliary supply and the unused DDR bank.", voltage="1.8 V")

    V1V0 = Supply("Zynq core, block RAM and processor.", voltage="1.0 V")

    V3V3L = Supply(
        "Low-noise 3.3 V for the amplifiers in front of the first mixer.",
        voltage="3.3 V",
    )

    V3V3A = Supply(
        "Low-noise 3.3 V for attenuators, RF switches and their latches.",
        voltage="3.3 V",
    )

    V1V8A = Supply("Low-noise 1.8 V for the analog supply of the ADC.", voltage="1.8 V")
