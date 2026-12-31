__doc__ = "RX_NODE 4-antenna coherent 4-band IF-FDM (DAB+ / DVB-T2 / LTE) with 4x 125 MSPS LVDS ADCs"
schema_version = "2.0"
extends = "rx_node_if_fdm_base"
variant = "if_fdm_4"
board = {"height_mm": 140.0}
library = {"top": "rx_node_if_fdm_4"}
rules = {
    "lo_to_channel_4": {
        "applies_to": ["R1", "R2", "R3", "R4"],
        "x_mm": [18.0, 96.0],
        "y_mm": [58.0, 82.0],
    },
    "strip_1": {
        "applies_to": ["ch1/[!a]*", "ch1/a[!d]*", "ch1/adc/[!R]*", "ch1/adc/R_C*"],
        "y_mm": [2.0, 30.0],
    },
    "strip_2": {
        "applies_to": ["ch2/[!a]*", "ch2/a[!d]*", "ch2/adc/[!R]*", "ch2/adc/R_C*"],
        "y_mm": [30.0, 58.0],
    },
    "strip_3": {
        "applies_to": ["ch3/[!a]*", "ch3/a[!d]*", "ch3/adc/[!R]*", "ch3/adc/R_C*"],
        "y_mm": [82.0, 110.0],
    },
    "strip_4": {
        "applies_to": ["ch4/[!a]*", "ch4/a[!d]*", "ch4/adc/[!R]*", "ch4/adc/R_C*"],
        "y_mm": [110.0, 138.0],
    },
    "front_supply": {"y_mm": [58.0, 82.0]},
    "lo_splitters": {"y_mm": [58.0, 82.0]},
    "lo_1": {"y_mm": [58.0, 82.0]},
    "lo_2": {"y_mm": [58.0, 82.0]},
    "lo_3": {"y_mm": [58.0, 82.0]},
    "lo_4": {"y_mm": [58.0, 82.0]},
    "clock": {"y_mm": [58.0, 82.0]},
    "bucks": {"y_mm": [0.0, 36.0]},
    "control_buffer": {"y_mm": [12.0, 44.0]},
    "converter_supply": {"y_mm": [2.0, 44.0]},
    "usb_power": {"y_mm": [84.0, 118.0]},
    "zynq": {"y_mm": [57.0, 83.0]},
    "zynq_support": {"y_mm": [45.0, 95.0]},
    "analog_supply": {"y_mm": [40.0, 90.0]},
    "headers_and_leds": {"y_mm": [42.0, 112.0]},
    "usb3_recorder": {"y_mm": [106.0, 140.0]},
    "usb_bridge": {"y_mm": [82.0, 116.0]},
    "gpsdo": {"y_mm": [122.0, 140.0]},
    "converter_line_ends": {"y_mm": [55.0, 85.0]},
}
