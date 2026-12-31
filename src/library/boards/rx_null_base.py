__doc__ = "What receivers with an analog network in front of the first amplifier share: where the channels, oscillators, converters and the digital part go. The antennas lie to the left of them."
schema_version = "2.0"
extends = "rx_node_base"
board = {"layer": {"In2.Cu": {"fed_by_tracks": ["adc?/FB1"]}}}
rules = {
    "strip_channel_2": {"applies_to": ["ch2/*"], "y_mm": [30.0, 58.0]},
    "strip_channel_1": {"applies_to": ["ch1/*"], "y_mm": [2.0, 30.0]},
    "stage_1_image_filter_mixer": {
        "applies_to": ["ch?/rx/image/*", "ch?/rx/mx1/*"],
        "x_mm": [46.0, 58.0],
    },
    "stage_2_first_saw": {
        "applies_to": ["ch?/rx/bal/*", "ch?/rx/FL1"],
        "x_mm": [51.0, 71.0],
    },
    "stage_3_gain": {
        "applies_to": ["ch?/rx/dsa/*", "ch?/rx/amp/*", "ch?/rx/pad/*", "ch?/rx/ctl/*"],
        "x_mm": [67.0, 86.0],
    },
    "stage_4_second_saw": {"applies_to": ["ch?/rx/FL2"], "x_mm": [81.0, 96.0]},
    "stage_5_mixer": {"applies_to": ["ch?/rx/mx2/*"], "x_mm": [91.0, 105.0]},
    "stage_6_driver": {"applies_to": ["ch?/rx/drv/*"], "x_mm": [101.0, 117.4]},
    "stage_supply": {"applies_to": ["ch?/rx/ldo/*"], "x_mm": [46.0, 117.4]},
    "bucks": {"y_mm": [0.0, 36.0]},
    "control_buffer": {"y_mm": [12.0, 38.0]},
    "usb_power": {"y_mm": [82.0, 116.0]},
    "zynq": {"y_mm": [56.0, 82.0]},
    "zynq_support": {"y_mm": [44.0, 94.0]},
    "converter_supply": {"y_mm": [2.0, 42.0]},
    "analog_supply": {"y_mm": [40.0, 88.0]},
    "headers_and_leds": {"y_mm": [42.0, 110.0]},
    "usb3_recorder": {"y_mm": [104.0, 138.0]},
    "usb_bridge": {"y_mm": [74.0, 112.0]},
    "gpsdo": {"y_mm": [118.0, 138.0]},
    "front_supply": {
        "applies_to": ["power/l3v3l/*"],
        "x_mm": [0.0, 52.0],
        "y_mm": [30.0, 104.0],
    },
    "channel_links": {"applies_to": ["ch?/R1"], "x_mm": [40.0, 117.4]},
    "lo_splitters": {
        "applies_to": ["lo/R*"],
        "x_mm": [42.0, 117.4],
        "y_mm": [58.0, 82.0],
    },
    "lo_1": {"applies_to": ["lo/lo1/*"], "x_mm": [42.0, 64.0], "y_mm": [58.0, 82.0]},
    "clock": {"applies_to": ["clock/*"], "x_mm": [74.0, 101.0], "y_mm": [58.0, 82.0]},
    "lo_2": {"applies_to": ["lo/lo2/*"], "x_mm": [98.0, 117.4], "y_mm": [58.0, 82.0]},
    "converter_1": {
        "applies_to": ["adc1/*"],
        "x_mm": [94.0, 117.4],
        "y_mm": [42.0, 76.0],
    },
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
}
