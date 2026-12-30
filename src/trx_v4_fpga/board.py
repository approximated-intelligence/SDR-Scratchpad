__doc__ = "TRX V4 with companion Lattice iCE40UP5K-SG48 low-power digital-mode FPGA coprocessor"
schema_version = "2.0"
extends = "trx_v4_base"
variant = "fpga"
library = {"top": "trx_v4_fpga", "path": "."}
net_classes = {
    "Clock_RF": {
        "width_mm": 0.09,
        "clearance_mm": 0.09,
        "via_mm": 0.4,
        "drill_mm": 0.2,
        "nets": [
            "/lo/tcxo_out",
            "/lo/xa",
            "/fpga/xo/CLK",
            "/lo/CLK0",
            "/lo/CLK1",
            "/lo/CLK2",
            "/mcu/OLED_SCL",
            "/mcu/OLED_SDA",
            "/lo/SCL",
            "/lo/SDA",
        ],
    }
}
