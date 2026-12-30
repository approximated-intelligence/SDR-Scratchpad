__doc__ = (
    "RX_NODE with three phase-coherent antennas and digital beamforming in the FPGA"
)
schema_version = "2.0"
extends = "rx_node_base"
variant = "digital_3"
rules = {
    "net_adc_bus_2": {
        "applies_to": {
            "nets": [
                "/adc2/D3_0",
                "/adc2/D3_1",
                "/adc2/D3_2",
                "/adc2/D3_3",
                "/adc2/D3_4",
                "/adc2/D3_5",
                "/adc2/D3_6",
                "/adc2/D3_7",
                "/adc2/D3_8",
                "/adc2/D3_9",
                "/adc2/D3_10",
                "/adc2/D3_11",
                "/adc2/D3_12",
                "/adc2/D3_13",
                "/adc2/DCO3",
                "/adc2/OR3",
            ]
        },
        "max_mm": 50.0,
        "max_skew_mm": 15.0,
    }
}
