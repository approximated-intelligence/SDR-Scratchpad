# SDR-Scratchpad

A small project to explore different receiver / transceiver architectures.


## QRP Class-E HF Transceiver

A small HF transceiver design for the **20 m** (`14.10 MHz`) and **40 m** (`7.05 MHz`) amateur bands, built around a **4.85 V / 1.65 W** Class-E power amplifier using the **EPC2037** enhancement-mode GaN FET.

## Receiver with Two Steered Analog Outputs

`rx_robust_3` ([`src/rx_robust_3/`](src/rx_robust_3/)) is a general receiver for two 8 MHz channels at once, anywhere in 474-690 MHz. Three antennas feed two analog outputs. It only receives.

- **Independent steering.** Behind each antenna the signal is split. Each output has its own level (0.5 dB steps) for every antenna and its own phase (5.6 degree steps) for antennas 2 and 3. So each output can add up a signal from one direction, or cancel one or two unwanted signals, whatever the other output does.
- **Passive up to the combiner.** Strong unwanted signals are cancelled **in front of** the first amplifier and the converters, which they would otherwise overload. The same attenuators lower a strong wanted signal.
- **Two frequencies.** Each output has its own first oscillator. Channels 1 and 2 are output a and antenna 3 alone at the first frequency, channels 3 and 4 output b and antenna 3 alone at the second. Antenna 3 is the reference for finding the settings, and for removing the rest in the logic with `adaptive_filter`.
- **Two antennas** are an assembly of the same board: add `rx_robust_two_antennas` to the end of `extends` in `board.py`.

| Calculated, not measured | |
| --- | --- |
| Noise figure | 11.3 dB, of which the split costs 3.3 dB |
| Depth of the null, one signal | about 50 dB |
| Depth of the null, two signals on two frequencies at one output | 31 dB typical, 24 dB in the worst of 42 cases |
| Strongest signal per antenna that an output can add up | about 0 dBm, with 56 dB to noise and products |

The depth is the average over 7.6 MHz, for ideal parts that are perfectly calibrated and antennas 26 cm apart that do not influence each other. Expect less in practice. A new setting of one output changes the load of the splitters a little, so check a deep null of the other output again.

- The amplifier of an output still sees every signal in the band that this output does not cancel.
- Avoid two channels that are 155 to 163 MHz apart: the first oscillator of the higher one then lies in the lower one.
- For another band, change the band filter, phase shifter, combiner, splitters and image filter.
- The Zynq is wired as on `rx_node_digital_4`. Software that finds the settings does not exist yet.

## Repository & Design Notebooks

The calculations are in [`Notebooks/`](Notebooks/), organized into five active analysis notebooks, and the TRX V4 board design ([`src/`](src/)), build/verification toolchain ([`tools/`](tools/)), and test suite ([`tests/`](tests/)) are now in the repository. 
