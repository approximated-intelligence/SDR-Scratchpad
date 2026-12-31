from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from gen_dsp_tables import write_hex_atomic


def parse_col_parity_dat(
    *, path: Path, n_chk: int = 83, n_bits: int = 174
) -> np.ndarray:
    rows = [
        [int(x) for x in ln.split()]
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and all(tok.isdigit() for tok in ln.split())
    ]
    H = np.zeros((n_chk, n_bits), dtype=np.uint8)
    for col, r_list in enumerate(rows[:n_bits]):
        for r1 in r_list:
            if r1 > 0:
                H[r1 - 1, col] = 1
    return H


def parse_generator_dat(*, path: Path, k_bits: int = 91, n_chk: int = 83) -> np.ndarray:
    lines = [
        ln.strip()
        for ln in path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and set(ln.strip()) <= {"0", "1"}
    ]
    P = np.array(
        [[int(ch) for ch in ln[:k_bits]] for ln in lines[:n_chk]], dtype=np.uint8
    )
    return np.concatenate((np.eye(k_bits, dtype=np.uint8), P.T), axis=1)


def ccsds_ar4ja_h(
    *, spec_json: Path, submatrix_m: int = 128, rate: str = "1/2"
) -> np.ndarray:
    spec = json.loads(spec_json.read_text(encoding="utf-8"))
    m_idx = spec["m_values"].index(submatrix_m)
    theta_k, phi_all = (spec["theta_k"], spec["phi"])
    m4 = submatrix_m // 4

    def perm(k1: int) -> np.ndarray:
        k = k1 - 1
        i = np.arange(submatrix_m)
        j = 4 * i // submatrix_m
        cols = (
            m4 * ((theta_k[k] + j) % 4)
            + (np.array([phi_all[int(jj)][k][m_idx] for jj in j]) + i) % m4
        )
        P = np.zeros((submatrix_m, submatrix_m), dtype=np.uint8)
        P[i, cols] = 1
        return P

    eye, z = (
        np.eye(submatrix_m, dtype=np.uint8),
        np.zeros((submatrix_m, submatrix_m), dtype=np.uint8),
    )
    H = np.block(
        [
            [z, z, eye, z, (eye ^ perm(1)) % 2],
            [eye, eye, z, eye, (perm(2) ^ perm(3) ^ perm(4)) % 2],
            [eye, (perm(5) ^ perm(6)) % 2, z, (perm(7) ^ perm(8)) % 2, eye],
        ]
    )
    for r_tag, ks in spec["rate_extensions"]:
        if rate == "1/2":
            break
        ext = np.block(
            [
                [z, z],
                [(perm(ks[0]) ^ perm(ks[1]) ^ perm(ks[2])) % 2, eye],
                [eye, (perm(ks[3]) ^ perm(ks[4]) ^ perm(ks[5])) % 2],
            ]
        )
        H = np.concatenate((ext, H), axis=1)
        if rate == r_tag:
            break
    return H[:, :-submatrix_m]


def write_ldpc_roms(H: np.ndarray, out_dir: Path, prefix: str) -> None:
    row_ends, cols = ([], [])
    for r in range(H.shape[0]):
        nz = np.flatnonzero(H[r]).tolist()
        cols.extend(nz)
        row_ends.append(len(cols))
    write_hex_atomic(out_dir / f"{prefix}_row_end.hex", [f"{v:x}" for v in row_ends])
    write_hex_atomic(out_dir / f"{prefix}_edge_col.hex", [f"{v:x}" for v in cols])


def main() -> int:
    out_dir = Path("rtl/rom")
    pub_dir = Path("ft4_ft8_public")
    ft8 = (pub_dir / "parity.dat", pub_dir / "generator.dat")
    missing = [p for p in ft8 if not p.exists()]
    if not missing:
        H_ft8 = parse_col_parity_dat(path=ft8[0])
        G_ft8 = parse_generator_dat(path=ft8[1])
        assert int(np.max(G_ft8 @ H_ft8.T % 2)) == 0
        write_ldpc_roms(H_ft8, out_dir, "ft8_174_91")
        write_hex_atomic(
            out_dir / "ft8_174_91_g.hex",
            ["".join(str(int(b)) for b in row) for row in G_ft8],
        )
    ccsds_json = Path("rtl/rom/ccsds_ar4ja_tables.json")
    if not ccsds_json.exists():
        missing.append(ccsds_json)
    else:
        write_ldpc_roms(
            ccsds_ar4ja_h(spec_json=ccsds_json, submatrix_m=128, rate="1/2"),
            out_dir,
            "ccsds_256_128",
        )
    write_golay24_rom(out_dir)
    for prefix, k_bits, n_bits in (
        ("fst4_240_101", 101, 240),
        ("fst4w_240_74", 74, 240),
        ("msk144_128_90", 90, 128),
    ):
        missing += emit_code(
            generator=Path("code_tables/matrices") / f"generator_{prefix}.dat",
            parity=Path("code_tables/matrices") / f"parity_{prefix}.dat",
            out_dir=out_dir,
            prefix=prefix,
            k_bits=k_bits,
            n_bits=n_bits,
        )
    write_sync_roms(out_dir)
    if missing:
        names = ", ".join(str(p) for p in missing)
        print(
            f"FAILED: no tables written for missing input {names}",
            file=sys.stderr,
            flush=True,
        )
        return 1
    print(f"SUCCESS: wrote ROMs from disk inputs to {out_dir}", flush=True)
    return 0


def write_golay24_rom(out_dir: Path) -> None:
    rows = []
    for i in range(12):
        rem = 1 << 11 + i
        for bit in range(22, 10, -1):
            if rem & 1 << bit:
                rem ^= 2787 << bit - 11
        par_bit = int(rem.bit_count() % 2 == 0)
        rows.append(rem << 1 | par_bit)
    write_hex_atomic(out_dir / "golay24_p.hex", [f"{v:03x}" for v in rows])


def emit_code(
    *,
    generator: Path,
    parity: Path,
    out_dir: Path,
    prefix: str,
    k_bits: int,
    n_bits: int,
) -> list[Path]:
    """Writes the generator for osd_basis and the sparse checks for ldpc_decoder. Returns the files that are missing.

    The checks can not be taken from the generator: those are dense, and min-sum decoding does not work with them.
    """
    missing = [p for p in (generator, parity) if not p.exists()]
    if missing:
        return missing
    n_chk = n_bits - k_bits
    G = parse_generator_dat(path=generator, k_bits=k_bits, n_chk=n_chk)
    H = parse_col_parity_dat(path=parity, n_chk=n_chk, n_bits=n_bits)
    if (G @ H.T % 2).any():
        raise ValueError(f"{generator} and {parity} do not describe one code")
    write_ldpc_roms(H, out_dir, prefix)
    write_hex_atomic(
        out_dir / f"{prefix}_g.hex", ["".join(str(int(b)) for b in row) for row in G]
    )
    return []


def write_sync_roms(out_dir: Path) -> None:
    ft8_costas = (3, 1, 4, 0, 6, 5, 2)
    ft8_pos = [off + k for off in (0, 36, 72) for k in range(7)]
    ft8_tones = [t for _ in (0, 36, 72) for t in ft8_costas]
    write_hex_atomic(out_dir / "ft8_sync_pos.hex", [f"{p:x}" for p in ft8_pos])
    write_hex_atomic(out_dir / "ft8_sync_tone.hex", [f"{t:x}" for t in ft8_tones])
    ft4_arrays = ((0, 1, 3, 2), (1, 0, 2, 3), (2, 3, 1, 0), (3, 2, 0, 1))
    ft4_pos = [off + k for off in (1, 34, 67, 100) for k in range(4)]
    ft4_tones = [t for arr in ft4_arrays for t in arr]
    write_hex_atomic(out_dir / "ft4_sync_pos.hex", [f"{p:x}" for p in ft4_pos])
    write_hex_atomic(out_dir / "ft4_sync_tone.hex", [f"{t:x}" for t in ft4_tones])
    fst4_s1, fst4_s2 = ((0, 1, 3, 2, 1, 0, 2, 3), (2, 3, 1, 0, 3, 2, 0, 1))
    fst4_offs = (0, 38, 76, 114, 152)
    fst4_pos = [off + k for off in fst4_offs for k in range(8)]
    fst4_tones = [t for idx in range(5) for t in (fst4_s1 if idx % 2 == 0 else fst4_s2)]
    write_hex_atomic(out_dir / "fst4_sync_pos.hex", [f"{p:x}" for p in fst4_pos])
    write_hex_atomic(out_dir / "fst4_sync_tone.hex", [f"{t:x}" for t in fst4_tones])


if __name__ == "__main__":
    sys.exit(main())
