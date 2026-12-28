__doc__ = "RX_NODE 3-Antenna Coherent 4-Band IF-FDM (DAB+ / DVB-T2 / LTE) with 3x 125 MSPS LVDS ADCs"
schema_version = "2.0"
extends = "rx_node_base"
variant = "if_fdm_3"
library = {"top": "rx_node_if_fdm", "path": "library"}
net_classes = {
    "LVDS_100R": {
        "width_mm": 0.15,
        "clearance_mm": 0.2,
        "via_mm": 0.4,
        "drill_mm": 0.2,
        "nets": [
            "/clock/ADC1_CLK_P",
            "/clock/ADC1_CLK_M",
            "/clock/ADC2_CLK_P",
            "/clock/ADC2_CLK_M",
            "/clock/ADC3_CLK_P",
            "/clock/ADC3_CLK_M",
        ],
    }
}
rules = {
    "net_lvds_adc_clocks": {
        "applies_to": {
            "nets": [
                "/clock/ADC1_CLK_P",
                "/clock/ADC1_CLK_M",
                "/clock/ADC2_CLK_P",
                "/clock/ADC2_CLK_M",
                "/clock/ADC3_CLK_P",
                "/clock/ADC3_CLK_M",
            ]
        },
        "max_mm": 45.0,
        "max_skew_mm": 0.25,
    }
}
