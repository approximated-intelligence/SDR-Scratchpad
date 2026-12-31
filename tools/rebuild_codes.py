"""Rebuild the MSK144, FST4, FST4W and Q65 codes from encoded messages only.

Reads code_tables/program_output and writes code_tables/matrices and rtl/rom. Needs no packages.
"""

import random
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAY = {0: (0, 0), 1: (0, 1), 2: (1, 1), 3: (1, 0)}
MSK_SYNC = [0, 1, 1, 1, 0, 0, 1, 0]
Q65_SYNC = "0 8 11 12 14 21 22 25 26 32 34 37 45 49 54 59 61 65 68 73 75 84"


def msk144_words(text):
    half = re.findall(r"^\s*([01]{72})\s*$", text, re.MULTILINE)
    words = []
    for a, b in zip(half[::2], half[1::2]):
        bits = [0]
        for k, tone in enumerate(map(int, (a + b)[:143])):
            bits.append(bits[-1] ^ tone ^ (k & 1))
        assert bits[:8] == bits[56:64] == MSK_SYNC
        words.append(bits[8:56] + bits[64:])
    return words


def fst4_words(text, flag):
    words = []
    for part in text.split("=== ")[1:]:
        found = re.search(r"Channel symbols:\s*((?:[0-3]{10}\s*){16})", part)
        if part.split()[1] == flag and found:
            tones = [int(c) for c in re.sub(r"\s", "", found[1])]
            data = [t for i in range(4) for t in tones[8 + 38 * i : 38 + 38 * i]]
            words.append([b for t in data for b in GRAY[t]])
    return words


def dual(words, n):
    """All parity relations that every word satisfies, as a basis of bit masks."""
    pivots = {}
    for word in words:
        w = sum(b << i for i, b in enumerate(word))
        for p, row in pivots.items():
            if w >> p & 1:
                w ^= row
        if w:
            p = (w & -w).bit_length() - 1
            pivots = {q: r ^ w if r >> p & 1 else r for q, r in pivots.items()} | {p: w}
    free = [f for f in range(n) if f not in pivots]
    return [1 << f | sum(1 << p for p, r in pivots.items() if r >> f & 1) for f in free]


def sparse_checks(basis, n, weight, count):
    """Search the relations for the sparse ones, which are the LDPC checks."""
    rng, found, quiet = random.Random(1), set(), 0
    while len(found) < count or quiet < 200:
        rows, r, before = basis[:], 0, len(found)
        for c in rng.sample(range(n), n):
            p = next((i for i in range(r, len(rows)) if rows[i] >> c & 1), None)
            if p is None:
                continue
            rows[r], rows[p] = rows[p], rows[r]
            rows = [
                x ^ rows[r] if i != r and x >> c & 1 else x for i, x in enumerate(rows)
            ]
            r += 1
            if r == len(rows):
                break
        found |= {x for x in rows if x.bit_count() <= weight}
        found |= {
            a ^ b for a, b in combinations(rows, 2) if (a ^ b).bit_count() <= weight
        }
        quiet = quiet + 1 if len(found) == before else 0
    return sorted([i for i in range(n) if f >> i & 1] for f in found)


def parity_generator(checks, n, k):
    rows = [sum(1 << i for i in c) for c in checks]
    for r, c in enumerate(range(k, n)):
        p = next(i for i in range(r, len(rows)) if rows[i] >> c & 1)
        rows[r], rows[p] = rows[p], rows[r]
        rows = [x ^ rows[r] if i != r and x >> c & 1 else x for i, x in enumerate(rows)]
    return [[x >> i & 1 for i in range(k)] for x in rows]


def write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{x}\n" for x in lines), encoding="utf-8")


def write_ldpc(out, name, title, words, n, k, weight):
    m = n - k
    checks = sparse_checks(dual(words, n), n, weight, m)
    gen = parity_generator(checks, n, k)
    uses = Counter(i for c in checks for i in c)
    assert len(checks) == m and set(uses.values()) == {3}
    for w in words:
        assert [sum(a & b for a, b in zip(g, w)) & 1 for g in gen] == w[k:]
    cols = [[r + 1 for r, c in enumerate(checks) if i in c] for i in range(n)]
    head = f"{title} ({n},{k}) LDPC code."
    note = (
        "One line per codeword bit, listing the check rows (1-based) that contain it."
    )
    rows = [" ".join(f"{r:3d}" for r in c) for c in cols]
    write(
        out / f"code_tables/matrices/parity_{name}.dat",
        [f"Sparse {m}x{n} parity-check matrix, {head}", note, "", *rows],
    )
    note = f"The matrix has {k} columns and {m} rows, one row per parity bit."
    rows = ["".join(map(str, g)) for g in gen]
    write(
        out / f"code_tables/matrices/generator_{name}.dat",
        [f"Generator matrix, {head}", note, "", *rows],
    )
    ends = [sum(map(len, checks[: r + 1])) for r in range(m)]
    write(out / f"rtl/rom/{name}_row_end.hex", [f"{x:x}" for x in ends])
    write(out / f"rtl/rom/{name}_edge_col.hex", [f"{i:x}" for c in checks for i in c])
    unit = [[int(i == j) for j in range(k)] + [g[i] for g in gen] for i in range(k)]
    write(out / f"rtl/rom/{name}_g.hex", ["".join(map(str, u)) for u in unit])
    print(f"SUCCESS {name}: {len(words)} messages, {m} checks, {ends[-1]} edges")


def write_q65(out, text):
    exp = [1]
    for _ in range(62):
        v = exp[-1] << 1
        exp.append(v ^ 67 if v & 64 else v)
    log = {v: i for i, v in enumerate(exp)}

    def mul(a, b):
        return exp[(log[a] + log[b]) % 63] if a and b else 0

    found = re.findall(r"Codeword with CRC symbols \(65 symbols\)([\d\s]+)", text)
    words = [list(map(int, w.split())) for w in found]
    rows = [w[:] for w in words]
    for c in range(15):
        p = next(i for i in range(c, len(rows)) if rows[i][c])
        rows[c], rows[p] = rows[p], rows[c]
        q = exp[-log[rows[c][c]] % 63]
        rows[c] = [mul(q, x) for x in rows[c]]
        for i, row in enumerate(rows):
            if i != c and row[c]:
                rows[i] = [x ^ mul(row[c], y) for x, y in zip(row, rows[c])]
    assert not any(map(any, rows[15:]))
    gen = [r[15:] for r in rows[:15]]
    steps = []
    for j in range(51):
        diff = [(g[j - 1] if j else 0) ^ (g[j] if j < 50 else 0) for g in gen]
        ((i, v),) = [(i, v) for i, v in enumerate(diff) if v]
        steps.append((i, log[v]))
    lines = [" ".join(f"{g[j]:2d}" for g in gen) for j in range(50)]
    head = "Generator matrix, Q65 (65,15) code over GF(64), polynomial x^6+x+1."
    note = "The matrix has 15 columns (input symbols) and 50 rows (parity symbols), values 0 to 63."
    write(
        out / "code_tables/matrices/generator_q65_65_15.dat", [head, note, "", *lines]
    )
    write(out / "rtl/rom/q65_65_15_ra_idx.hex", [f"{i:x}" for i, _ in steps])
    write(out / "rtl/rom/q65_65_15_ra_wlog.hex", [f"{w:x}" for _, w in steps])
    write(
        out / "rtl/rom/q65_sync_pos.hex", [f"{p:x}" for p in map(int, Q65_SYNC.split())]
    )
    print(f"SUCCESS q65_65_15: {len(words)} messages, 51 accumulator steps")


def main(out=ROOT):
    msk, fst, extra = (
        (ROOT / "code_tables/program_output" / f).read_text(encoding="utf-8")
        for f in ("msk144_out.txt", "fst4_out.txt", "codes2_out.txt")
    )
    write_q65(out, extra)
    write_ldpc(out, "msk144_128_90", "MSK144", msk144_words(msk), 128, 90, 11)
    write_ldpc(out, "fst4_240_101", "FST4", fst4_words(fst, "F"), 240, 101, 6)
    write_ldpc(out, "fst4w_240_74", "FST4W", fst4_words(fst + extra, "T"), 240, 74, 5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
