__doc__ = (
    "RX_NODE with four phase-coherent antennas and digital beamforming in the FPGA"
)
schema_version = "2.0"
extends = "rx_node_digital_base"
variant = "digital_4"
board = {"height_mm": 130.0}
library = {"top": "rx_node_digital_4"}
rules = {
    "lo_to_channel_4": {
        "applies_to": ["R1", "R2"],
        "x_mm": [42.0, 117.4],
        "y_mm": [54.0, 76.0],
    },
    "antenna_4_connector": {"applies_to": ["path4/input/*"], "x_mm": [0.0, 14.0]},
    "antenna_4_band_filter": {"applies_to": ["path4/band/*"], "x_mm": [8.0, 24.0]},
    "antenna_4_level": {
        "applies_to": ["path4/dsa/*", "path4/ctl/*"],
        "x_mm": [19.0, 33.0],
    },
    "antenna_4_amplifier": {"applies_to": ["path4/lna/*"], "x_mm": [29.0, 40.0]},
    "strip_1": {"applies_to": ["front/path1/*", "ch1/*"], "y_mm": [2.0, 28.5]},
    "strip_2": {"applies_to": ["front/path2/*", "ch2/*"], "y_mm": [28.5, 55.0]},
    "strip_3": {"applies_to": ["front/path3/*", "ch3/*"], "y_mm": [75.5, 102.0]},
    "strip_4": {"applies_to": ["path4/*", "ch4/*"], "y_mm": [102.0, 128.0]},
    "front_supply": {"y_mm": [55.0, 76.0]},
    "lo_splitters": {"y_mm": [55.0, 76.0]},
    "lo_1": {"y_mm": [55.0, 76.0]},
    "clock": {"y_mm": [55.0, 76.0]},
    "lo_2": {"y_mm": [55.0, 76.0]},
    "converter_1": {"y_mm": [28.0, 62.0]},
    "converter_2": {"y_mm": [70.0, 104.0]},
    "bucks": {"y_mm": [0.0, 36.0]},
    "control_buffer": {"y_mm": [12.0, 42.0]},
    "converter_supply": {"y_mm": [2.0, 42.0]},
    "usb_power": {"y_mm": [80.0, 114.0]},
    "zynq": {"y_mm": [52.0, 76.0]},
    "zynq_support": {"y_mm": [42.0, 92.0]},
    "analog_supply": {"y_mm": [40.0, 88.0]},
    "headers_and_leds": {"y_mm": [40.0, 110.0]},
    "usb3_recorder": {"y_mm": [96.0, 130.0]},
    "usb_bridge": {"y_mm": [75.0, 110.0]},
    "gpsdo": {"y_mm": [112.0, 130.0]},
}
