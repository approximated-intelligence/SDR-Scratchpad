__doc__ = "RX_NODE 3-Antenna Coherent 4-Band IF-FDM (DAB+ / DVB-T2 / LTE) with 3x 125 MSPS LVDS ADCs"
schema_version = "2.0"
extends = "rx_node_if_fdm_base"
variant = "if_fdm_3"
library = {"top": "rx_node_if_fdm_3"}
rules = {
    "strip_1": {
        "applies_to": ["ch1/[!a]*", "ch1/a[!d]*", "ch1/adc/[!R]*", "ch1/adc/R_C*"],
        "y_mm": [2.0, 31.0],
    },
    "strip_2": {
        "applies_to": ["ch2/[!a]*", "ch2/a[!d]*", "ch2/adc/[!R]*", "ch2/adc/R_C*"],
        "y_mm": [55.0, 82.0],
    },
    "strip_3": {
        "applies_to": ["ch3/[!a]*", "ch3/a[!d]*", "ch3/adc/[!R]*", "ch3/adc/R_C*"],
        "y_mm": [82.0, 109.0],
    },
    "front_supply": {"y_mm": [32.0, 54.0]},
    "lo_splitters": {"y_mm": [32.0, 54.0]},
    "lo_1": {"y_mm": [32.0, 54.0]},
    "lo_2": {"y_mm": [32.0, 54.0]},
    "lo_3": {"y_mm": [32.0, 54.0]},
    "lo_4": {"y_mm": [32.0, 54.0]},
    "clock": {"y_mm": [32.0, 54.0]},
    "bucks": {"y_mm": [0.0, 36.0]},
    "control_buffer": {"y_mm": [12.0, 38.0]},
    "converter_supply": {"y_mm": [2.0, 38.0]},
    "usb_power": {"y_mm": [62.0, 96.0]},
    "zynq": {"y_mm": [36.0, 60.0]},
    "zynq_support": {"y_mm": [26.0, 76.0]},
    "analog_supply": {"y_mm": [28.0, 68.0]},
    "headers_and_leds": {"y_mm": [28.0, 90.0]},
    "usb3_recorder": {"y_mm": [78.0, 110.0]},
    "usb_bridge": {"y_mm": [59.0, 94.0]},
    "gpsdo": {"y_mm": [92.0, 110.0]},
    "converter_line_ends": {"y_mm": [34.0, 62.0]},
}
