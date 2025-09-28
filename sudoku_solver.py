from __future__ import annotations
import argparse
import sys
from typing import List, Optional, Iterable
N = 9
ALL = (1 << N) - 1 

def mask_for(d: int) -> int:
    return 1 << (d - 1)

def bit_to_digit(m: int) -> int:
    # m is a single-bit mask
    return m.bit_length()


def bit_count(x: int) -> int:
    return x.bit_count()

rows = [list(range(r * 9, r * 9 + 9)) for r in range(9)]
cols = [list(range(c, 81, 9)) for c in range(9)]
boxes = []
for br in range(3):
    for bc in range(3):
        box = []
        for r in range(3):
            for c in range(3):
                box.append((br * 3 + r) * 9 + (bc * 3 + c))
        boxes.append(box)

cell_to_units = []
cell_to_peers = []
for idx in range(81):
    r, c = divmod(idx, 9)
    b = (r // 3) * 3 + (c // 3)
    unit_cells = [rows[r], cols[c], boxes[b]]
    cell_to_units.append(unit_cells)
    peers = set(rows[r] + cols[c] + boxes[b])
    peers.remove(idx)
    cell_to_peers.append(list(peers))

def parse_puzzle(p: str) -> List[int]:
    """Parse 81 chars (digits 1-9, '.' or '0' for empty) into list[int] of length 81."""
    chars = [ch for ch in p if not ch.isspace()]
    if len(chars) != 81:
        raise ValueError(f"Expected 81 cells, got {len(chars)}")
    vals: List[int] = []
    for ch in chars:
        if ch in ".0":
            vals.append(0)
        elif ch.isdigit() and ch != "0":
            d = int(ch)
            if 1 <= d <= 9:
                vals.append(d)
            else:
                raise ValueError("Digits must be 1-9")
        else:
            raise ValueError(f"Invalid character: {ch!r}")
    return vals

def format_grid(vals: List[int]) -> str:
    out = []
    for r in range(9):
        row = []
        for c in range(9):
            v = vals[r * 9 + c]
            row.append(str(v))
            if c in (2, 5):
                row.append("|")
        out.append(" ".join(row))
        if r in (2, 5):
            out.append("-" * 21)
    return "\n".join(out)

def candidates_from_grid(grid: List[int]) -> Optional[List[int]]:
    """Initialize candidate masks from given grid. Return None if contradiction detected."""
    cand = [ALL] * 81
    for i, v in enumerate(grid):
        if v != 0:
            cand[i] = mask_for(v)
    queue: List[int] = [i for i, v in enumerate(grid) if v != 0]
    while queue:
        i = queue.pop()
        vmask = cand[i]
        for j in cell_to_peers[i]:
            if cand[j] & vmask:
                cand[j] &= ~vmask
                if cand[j] == 0:
                    return None
                if bit_count(cand[j]) == 1:
                    queue.append(j)
    return cand

def propagate(cand: List[int]) -> Optional[List[int]]:
    changed = True
    while changed:
        changed = False
        singles = [i for i in range(81) if bit_count(cand[i]) == 1]
        for i in singles:
            m = cand[i]
            for j in cell_to_peers[i]:
                if cand[j] & m:
                    newmask = cand[j] & ~m
                    if newmask == 0:
                        return None
                    if newmask != cand[j]:
                        cand[j] = newmask
                        changed = True
        for unit in rows + cols + boxes:
            for d in range(1, 10):
                m = mask_for(d)
                spots = [i for i in unit if cand[i] & m]
                if len(spots) == 0:
                    return None
                if len(spots) == 1:
                    i = spots[0]
                    if cand[i] != m:
                        cand[i] = m
                        changed = True
    return cand


def solved(cand: List[int]) -> bool:
    return all(bit_count(m) == 1 for m in cand)


def search(cand: List[int]) -> Optional[List[int]]:
    cand = propagate(cand.copy())
    if cand is None:
        return None
    if solved(cand):
        return cand
    i, m = min(
        ((i, cand[i]) for i in range(81) if bit_count(cand[i]) > 1),
        key=lambda x: bit_count(x[1]),
    )
    bits = cand[i]
    b = 1
    while b <= ALL:
        if bits & b:
            cand_try = cand.copy()
            cand_try[i] = b
            res = search(cand_try)
            if res is not None:
                return res
        b <<= 1
    return None


def solve(puzzle: str) -> Optional[List[int]]:
    grid = parse_puzzle(puzzle)
    cand = candidates_from_grid(grid)
    if cand is None:
        return None
    cand = propagate(cand)
    if cand is None:
        return None
    res = search(cand)
    if res is None:
        return None
    return [bit_to_digit(m) for m in res]


def solve_many(puzzles: Iterable[str]) -> Iterable[Optional[List[int]]]:
    for p in puzzles:
        p = p.strip()
        if not p:
            continue
        yield solve(p)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Solve 9x9 Sudoku puzzles.")
    parser.add_argument(
        "puzzle",
        nargs="?",
        help='81-char puzzle string with "." or "0" for blanks',
    )
    parser.add_argument(
        "--file",
        "-f",
        help="Path to a file containing one puzzle per line (81 chars each).",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty print the solved grid(s).",
    )
    args = parser.parse_args(argv)

    try:
        if args.file:
            try:
                with open(args.file, "r", encoding="utf-8") as fh:
                    puzzles = [line.strip() for line in fh if line.strip()]
            except OSError as e:
                print(f"Error: cannot read file: {e}", file=sys.stderr)
                return 2
            any_unsolved = False
            for idx, sol in enumerate(solve_many(puzzles), start=1):
                if sol is None:
                    any_unsolved = True
                    print(f"Puzzle {idx}: no solution", file=sys.stderr)
                else:
                    if args.pretty:
                        print(f"Puzzle {idx}:\n{format_grid(sol)}\n")
                    else:
                        print("".join(str(v) for v in sol))
            return 3 if any_unsolved else 0

        if args.puzzle:
            sol = solve(args.puzzle)
            if sol is None:
                print("No solution.", file=sys.stderr)
                return 3
            print(format_grid(sol) if args.pretty else "".join(str(v) for v in sol))
            return 0

        data = sys.stdin.read().strip()
        if not data:
            parser.print_help(sys.stderr)
            return 2
        sol = solve(data)
        if sol is None:
            print("No solution.", file=sys.stderr)
            return 3
        print(format_grid(sol) if args.pretty else "".join(str(v) for v in sol))
        return 0

    except ValueError as e:
        print(f"Invalid input: {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())