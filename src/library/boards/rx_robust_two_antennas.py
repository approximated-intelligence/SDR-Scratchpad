__doc__ = "Assembly of rx_robust_3 for two antennas: antenna 2 is left out and both combiners get the values for two. Add it to the end of extends in board.py."
schema_version = "2.0"
assembly = {
    "no_antenna_2": {
        "not_fitted": [
            "front/ant2/*",
            "front/?/path2/*",
            "front/?/comb/L2",
            "front/?/comb/C2",
            "front/?/comb/R2",
        ],
        "parts": {
            "front/a/R1": "RES_0R_0402",
            "front/a/comb/C1": "CAP_3P9_0402_C0G",
            "front/a/comb/C3": "CAP_3P9_0402_C0G",
            "front/a/comb/L1": "IND_20N_0402",
            "front/a/comb/L3": "IND_20N_0402",
            "front/a/comb/C4": "CAP_8P2_0402_C0G",
            "front/b/R1": "RES_0R_0402",
            "front/b/comb/C1": "CAP_3P9_0402_C0G",
            "front/b/comb/C3": "CAP_3P9_0402_C0G",
            "front/b/comb/L1": "IND_20N_0402",
            "front/b/comb/L3": "IND_20N_0402",
            "front/b/comb/C4": "CAP_8P2_0402_C0G",
        },
    }
}
