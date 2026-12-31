__doc__ = "What the IF-FDM receivers with three and four antennas share"
schema_version = "2.0"
extends = "rx_node_base"
board = {"layer": {"In2.Cu": {"fed_by_tracks": ["ch?/adc/U_LDO", "ch?/adc/C_LDO_IN"]}}}
rules = {
    # columns from the antenna to the converter; each board adds one strip in y for each channel
    "antenna_connector": {"applies_to": ["ch?/inp/*"], "x_mm": [0.0, 10.0]},
    "antenna_amplifier": {"applies_to": ["ch?/lna/*"], "x_mm": [16.0, 27.0]},
    "band_filters": {"applies_to": ["ch?/flt_*/*"], "x_mm": [23.0, 37.0]},
    "mixer_pads": {"applies_to": ["ch?/pad?/*"], "x_mm": [31.0, 43.0]},
    "mixers": {"applies_to": ["ch?/mx?/*"], "x_mm": [37.0, 57.0]},
    "mixer_outputs": {
        "applies_to": ["ch?/L?P", "ch?/L?N", "ch?/C?A"],
        "x_mm": [47.0, 65.0],
    },
    "if_filters": {"applies_to": ["ch?/lpf?/*"], "x_mm": [54.0, 74.0]},
    "if_attenuators": {
        "applies_to": ["ch?/agc[1-4]/*", "ch?/ctl/*"],
        "x_mm": [66.0, 86.0],
    },
    "if_sum": {"applies_to": ["ch?/comb/*", "ch?/lpf_aa/*"], "x_mm": [80.0, 100.0]},
    "converters": {
        "applies_to": ["ch?/adc/[!R]*", "ch?/adc/R_C*"],
        "x_mm": [95.0, 117.4],
    },
    "converter_line_ends": {"applies_to": ["ch?/adc/R_T*"], "x_mm": [106.0, 124.0]},
    "channel_supply": {"applies_to": ["ch?/ldo/*"], "x_mm": [16.0, 90.0]},
    "front_supply": {"applies_to": ["power/l3v3l/*"], "x_mm": [0.0, 24.0]},
    "lo_splitters": {"applies_to": ["lo/R*"], "x_mm": [18.0, 96.0]},
    "lo_1": {"applies_to": ["lo/lo1/*"], "x_mm": [18.0, 40.0]},
    "lo_2": {"applies_to": ["lo/lo2/*"], "x_mm": [36.0, 58.0]},
    "lo_3": {"applies_to": ["lo/lo3/*"], "x_mm": [54.0, 76.0]},
    "lo_4": {"applies_to": ["lo/lo4/*"], "x_mm": [72.0, 94.0]},
    "clock": {"applies_to": ["clock/*"], "x_mm": [90.0, 117.4]},
    "antenna_attenuator": {
        "applies_to": ["ch?/agc0/*", "ch?/ctl0/*"],
        "x_mm": [5.0, 20.0],
    },
    "net_lvds_adc_clocks": {
        "applies_to": {"nets": ["/ch?/CLK_?"]},
        "max_mm": 45.0,
        "max_skew_mm": 0.25,
    },
    "net_lvds_adc_data": {"applies_to": {"nets": ["/ch?/D*_?"]}, "max_skew_mm": 5.0},
}
