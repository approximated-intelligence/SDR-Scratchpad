from netlist_lang import Part, Pin, Underside, annotate, description, passive

@description('PIN diode, limiter position')
@annotate('Not fitted. Fit a real limiter diode only where a strong transmitter can come close')
class D_PIN_BAP51_02(Part, value='BAP51-02', footprint='Diode_SMD:D_SOD-523', dnp=True, underside=Underside.CLOSED, lcsc='C51315089'):
    K = Pin(1, passive)
    A = Pin(2, passive)
