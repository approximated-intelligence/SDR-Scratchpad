__doc__ = "What the digital beamforming receivers with three and four antennas share"
schema_version = "2.0"
extends = "rx_node_base"
board = {"layer": {"In2.Cu": {"fed_by_tracks": ["adc?/FB1"]}}}
rules = {
    # columns from the antenna to the converter; each board adds one strip in y for each channel
    "antenna_stage_1_connector": {
        "applies_to": ["front/path?/input/*"],
        "x_mm": [0.0, 14.0],
    },
    "antenna_stage_2_band_filter": {
        "applies_to": ["front/path?/band/*"],
        "x_mm": [8.0, 24.0],
    },
    "antenna_stage_3_level": {
        "applies_to": ["front/path?/dsa/*", "front/path?/ctl/*"],
        "x_mm": [19.0, 33.0],
    },
    "antenna_stage_4_amplifier": {
        "applies_to": ["front/path?/lna/*"],
        "x_mm": [29.0, 40.0],
    },
    "stage_1_image_filter_mixer": {
        "applies_to": ["ch?/rx/image/*", "ch?/rx/mx1/*"],
        "x_mm": [40.0, 54.0],
    },
    "stage_2_first_saw": {
        "applies_to": ["ch?/rx/bal/*", "ch?/rx/FL1"],
        "x_mm": [47.0, 68.0],
    },
    "stage_3_gain": {
        "applies_to": ["ch?/rx/dsa/*", "ch?/rx/amp/*", "ch?/rx/pad/*", "ch?/rx/ctl/*"],
        "x_mm": [64.0, 84.0],
    },
    "stage_4_second_saw": {"applies_to": ["ch?/rx/FL2"], "x_mm": [79.0, 94.0]},
    "stage_5_mixer": {"applies_to": ["ch?/rx/mx2/*"], "x_mm": [89.0, 104.0]},
    "stage_6_driver": {"applies_to": ["ch?/rx/drv/*"], "x_mm": [98.0, 117.4]},
    "stage_supply": {"applies_to": ["ch?/rx/ldo/*"], "x_mm": [40.0, 117.4]},
    "front_supply": {"applies_to": ["power/l3v3l/*"], "x_mm": [0.0, 40.0]},
    "channel_links": {"applies_to": ["ch?/R1"], "x_mm": [40.0, 117.4]},
    "antenna_links": {"applies_to": ["front/R?"], "x_mm": [0.0, 50.0]},
    "lo_splitters": {"applies_to": ["lo/R*"], "x_mm": [42.0, 117.4]},
    "lo_1": {"applies_to": ["lo/lo1/*"], "x_mm": [42.0, 68.0]},
    "clock": {"applies_to": ["clock/*"], "x_mm": [66.0, 95.0]},
    "lo_2": {"applies_to": ["lo/lo2/*"], "x_mm": [94.0, 117.4]},
    "converter_1": {"applies_to": ["adc1/*"], "x_mm": [94.0, 117.4]},
    "converter_2": {"applies_to": ["adc2/*"], "x_mm": [94.0, 117.4]},
    "net_adc_clocks": {
        "applies_to": {"nets": ["/adc?/CLK_?"]},
        "max_mm": 45.0,
        "max_skew_mm": 0.25,
    },
    "net_adc_bus_1": {
        "applies_to": {"nets": ["/adc1/D*", "/adc1/OR?"]},
        "max_mm": 50.0,
        "max_skew_mm": 15.0,
    },
    "net_adc_bus_2": {
        "applies_to": {"nets": ["/adc2/D*", "/adc2/OR?"]},
        "max_mm": 50.0,
        "max_skew_mm": 15.0,
    },
}
