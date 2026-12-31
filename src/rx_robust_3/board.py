__doc__ = "General receiver for 474-690 MHz: three antennas and two outputs that are steered on their own, each with an analog null or a sum in front of its first amplifier and with its own frequency"
schema_version = "2.0"
extends = ["rx_null_base"]
board = {
    "height_mm": 138.0,
    # the third oscillator and the second level of the antenna paths exist only here
    "crossings+": ["/front/?/path?/SDO", "/lo3/LE", "/lo3/LOCK"],
}
variant = "robust_3"
library = {"top": "rx_robust_3"}
rules = {
    "antenna_1": {
        "applies_to": ["front/ant1/*"],
        "x_mm": [0.0, 16.0],
        "y_mm": [52.0, 88.0],
    },
    "column_1": {"applies_to": ["front/?/path1/*"], "x_mm": [0.0, 16.0]},
    "antenna_2": {
        "applies_to": ["front/ant2/*"],
        "x_mm": [15.0, 31.0],
        "y_mm": [52.0, 88.0],
    },
    "column_2": {"applies_to": ["front/?/path2/*"], "x_mm": [15.0, 31.0]},
    "antenna_3": {
        "applies_to": ["front/ant3/*"],
        "x_mm": [30.0, 46.0],
        "y_mm": [52.0, 88.0],
    },
    "column_3": {"applies_to": ["front/?/path3/*"], "x_mm": [30.0, 46.0]},
    "level_a": {"applies_to": ["front/a/path?/dsa/*"], "y_mm": [38.0, 56.0]},
    "phase_a": {"applies_to": ["front/a/path?/phase/*"], "y_mm": [12.0, 46.0]},
    "latches_a": {"applies_to": ["front/a/path?/ctl/*"], "y_mm": [12.0, 56.0]},
    "output_a": {
        "applies_to": ["front/a/comb/*", "front/a/lna/*"],
        "x_mm": [14.0, 48.0],
        "y_mm": [2.0, 20.0],
    },
    "level_b": {"applies_to": ["front/b/path?/dsa/*"], "y_mm": [84.0, 102.0]},
    "phase_b": {"applies_to": ["front/b/path?/phase/*"], "y_mm": [94.0, 128.0]},
    "latches_b": {"applies_to": ["front/b/path?/ctl/*"], "y_mm": [84.0, 128.0]},
    "output_b": {
        "applies_to": ["front/b/comb/*", "front/b/lna/*"],
        "x_mm": [14.0, 48.0],
        "y_mm": [120.0, 136.0],
    },
    "control_links": {"applies_to": ["front/?/R1"], "x_mm": [0.0, 46.0]},
    "reference_a": {
        "applies_to": ["front/a/R2"],
        "x_mm": [30.0, 54.0],
        "y_mm": [30.0, 62.0],
    },
    "reference_b": {
        "applies_to": ["front/b/R2"],
        "x_mm": [30.0, 54.0],
        "y_mm": [78.0, 110.0],
    },
    "strip_channel_3": {"applies_to": ["ch3/*"], "y_mm": [109.0, 136.0]},
    "strip_channel_4": {"applies_to": ["ch4/*"], "y_mm": [82.0, 109.0]},
    "lo_3": {"applies_to": ["lo3/*"], "x_mm": [58.0, 80.0], "y_mm": [58.0, 82.0]},
    "converter_2": {
        "applies_to": ["adc2/*"],
        "x_mm": [94.0, 117.4],
        "y_mm": [70.0, 106.0],
    },
    "lo_3_splitters": {
        "applies_to": ["R1", "R2", "R3"],
        "x_mm": [42.0, 117.4],
        "y_mm": [58.0, 82.0],
    },
    "net_adc_bus_2": {
        "applies_to": {"nets": ["/adc2/D*", "/adc2/OR?"]},
        "max_mm": 50.0,
        "max_skew_mm": 15.0,
    },
}
net_classes = {
    "RF_50R": {
        "nets+": [
            "/front/?/IN?",
            "/front/?/comb/IN_A",
            "/front/?/comb/OUT",
            "/front/?/comb/star",
            "/front/?/lna/*",
            "/front/ant?/OUT_?",
            "/front/ant?/band/*",
            "/lo3/OUT",
        ]
    },
    "RF_fine_pitch": {
        "nets+": [
            "/front/?/comb/IN_B",
            "/front/?/comb/IN_C",
            "/front/?/path?/phase/*",
            "/lo3/Net-(C*03-Pad1)",
            "/lo3/ldo/OUT",
        ]
    },
    "Control": {"nets+": ["/front/?/path?/SD?", "/lo3/LE", "/lo3/LOCK"]},
}
assembly = {
    "two_oscillators": {"not_fitted": ["lo/R3"]},
    "recorder": {"fitted": ["usb3_stream/U1", "usb3_stream/J1"]},
}
