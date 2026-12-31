# Code tables for FST4, FST4W, MSK144 and Q65

| Path | Content |
|---|---|
| `program_output/` | Encoded messages as the WSJT-X programs print them, the only input data |
| `matrices/` | Parity and generator matrices as readable text |
| `../rtl/rom/` | The same codes as ROM files for the Verilog |

`python3 tools/rebuild_codes.py` computes the matrices and the ROM files from the program output. It re-encodes every LDPC message and stops if one differs, and it stops if any Q65 message contradicts the table. `tests/test_rebuild_codes.py` compares the result with the files in the repository.

| Code | N_BITS | N_CHK | N_EDGE |
|---|---|---|---|
| `fst4_240_101` | 240 | 139 | 720 |
| `fst4w_240_74` | 240 | 166 | 720 |
| `msk144_128_90` | 128 | 38 | 384 |

LDPC ROMs: `_row_end.hex` and `_edge_col.hex` for the decoder, `_g.hex` (binary) for encoding, one codeword per message bit.

Q65 is a (65,15) repeat-accumulate code over GF(64), polynomial 67. `ra_idx` and `ra_wlog` hold 51 steps, `acc ^= x[idx] * 2^wlog`; steps 0 to 49 give the parity symbols and step 50 ends at 0. Input is 13 message and 2 CRC symbols; the CRC symbols are not transmitted.

## Origin

- All matrices are computed from messages encoded with the WSJT-X programs `fst4sim`, `msk144code` and `q65code`. The script uses no WSJT-X source code or table. The order of the LDPC check rows is sorted, not original.
- Sync positions, tone mappings, code sizes and the GF(64) polynomial are inputs of the script. They come from the published FST4 and MSK144 papers, the G4JNT write-ups on [LDPC modes](http://www.g4jnt.com/WSJT-X_LdpcModesCodingProcess.pdf) and [Q65](http://www.g4jnt.com/Q65_CodingProcess.pdf), and `tools/gen_fec_tables.py`.
- Earlier in this work the FST4 and FST4W tables were also supplied as text. The script does not use them, and its result is identical.
- FT8 and FT4 are not part of this folder. Their ROM files come from the public domain protocol package of their authors, see `tools/gen_fec_tables.py`.
