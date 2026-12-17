#!/usr/bin/env python3
"""Futoshiki Blitz solver.

Reads a batch from $MAKEFUN_INPUT_DIR/<id>.in (default /input) and writes
solved grids to $MAKEFUN_OUTPUT_DIR/<id>.out when such files exist;
otherwise reads stdin and writes stdout.

Input format: line 1 is T (1..32). Each puzzle: 'N K' (4<=N<=8), then N
lines of the grid (0 = empty), then K lines 'r1 c1 r2 c2' meaning
grid[r1][c1] < grid[r2][c2] (0-based). Rows and columns are permutations
of 1..N and the solution is unique.

Output format: for each puzzle, N lines of space-separated values, grids
written consecutively with no blank lines between them (a plain integer
stream, which is unambiguous because every grid is N x N).
"""
import os
import sys
from pathlib import Path


def bits(mask):
    """Yield values (1-based) present in a domain bitmask."""
    v = 1
    while mask:
        if mask & 1:
            yield v
        mask >>= 1
        v += 1


def popcount(mask):
    return bin(mask).count("1")


class Solver:
    def __init__(self, n, grid, constraints):
        self.n = n
        self.edges = [(r1 * n + c1, r2 * n + c2) for r1, c1, r2, c2 in constraints]
        full = (1 << n) - 1  # bit v-1 set <=> value v allowed
        self.domains = []
        for r in range(n):
            for c in range(n):
                v = grid[r][c]
                self.domains.append(1 << (v - 1) if v else full)
        # Row / column peer groups for all-different propagation.
        self.units = []
        for r in range(n):
            self.units.append([r * n + c for c in range(n)])
        for c in range(n):
            self.units.append([r * n + c for r in range(n)])
        self.peers = [set() for _ in range(n * n)]
        for unit in self.units:
            for cell in unit:
                self.peers[cell].update(unit)
        for cell in range(n * n):
            self.peers[cell].discard(cell)
        # All cells a choice here can disturb: row/col peers plus the
        # inequality neighbours on either side.
        self.neighbours = [set(p) for p in self.peers]
        for a, b in self.edges:
            self.neighbours[a].add(b)
            self.neighbours[b].add(a)
        # Static inequality-chain bounds: a cell with a chain of L cells
        # strictly below it is at least L+1, and with a chain of U cells
        # strictly above it is at most N-U. Seeding domains with these
        # bounds prunes long chains before any search happens (the dynamic
        # edge propagation in propagate() then tightens them further).
        lower, upper = self._chain_bounds()
        for cell in range(n * n):
            lo, hi = lower[cell], upper[cell]
            mask = ((1 << hi) - 1) & ~((1 << (lo - 1)) - 1)
            self.domains[cell] &= mask

    def _chain_bounds(self):
        """Longest strict-inequality chain below/above every cell.

        The constraint graph of a satisfiable puzzle is a DAG (a cycle
        would demand a value strictly less than itself), so longest paths
        come from a topological pass; cells in a cycle keep trivial bounds
        and propagate() reports the contradiction instead.
        """
        n_cells = self.n * self.n
        succ = [[] for _ in range(n_cells)]
        indegree = [0] * n_cells
        for a, b in self.edges:
            succ[a].append(b)
            indegree[b] += 1
        order, queue = [], [c for c in range(n_cells) if indegree[c] == 0]
        while queue:
            cell = queue.pop()
            order.append(cell)
            for nxt in succ[cell]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    queue.append(nxt)
        below = [0] * n_cells  # longest chain strictly below the cell
        for cell in order:
            for nxt in succ[cell]:
                below[nxt] = max(below[nxt], below[cell] + 1)
        above = [0] * n_cells  # longest chain strictly above the cell
        for cell in reversed(order):
            for nxt in succ[cell]:
                above[cell] = max(above[cell], above[nxt] + 1)
        lower = [below[c] + 1 for c in range(n_cells)]
        upper = [self.n - above[c] for c in range(n_cells)]
        return lower, upper

    def propagate(self, domains):
        """Prune domains in place; return False on contradiction.

        Combines, to a fixpoint:
        - inequality bounds: a < b forces a <= max(b)-1 and b >= min(a)+1,
          which iterated along chains yields longest-chain min/max bounds;
        - all-different: a singleton's value is removed from its row/col
          peers, and a value with only one home in a row/col is placed.
        """
        n = self.n
        changed = True
        while changed:
            changed = False
            for a, b in self.edges:
                da, db = domains[a], domains[b]
                if not da or not db:
                    return False
                max_b = db.bit_length()          # largest value in db
                min_a = (da & -da).bit_length()  # smallest value in da
                new_a = da & ((1 << (max_b - 1)) - 1)   # a <= max_b - 1
                new_b = db & ~((1 << min_a) - 1)        # b >= min_a + 1
                if not new_a or not new_b:
                    return False
                if new_a != da:
                    domains[a] = new_a
                    changed = True
                if new_b != db:
                    domains[b] = new_b
                    changed = True
            for unit in self.units:
                # Singleton elimination.
                seen_singletons = 0
                for cell in unit:
                    d = domains[cell]
                    if not d:
                        return False
                    if d & (d - 1) == 0:
                        if seen_singletons & d:
                            return False
                        seen_singletons |= d
                for cell in unit:
                    d = domains[cell]
                    if d & (d - 1):
                        new = d & ~seen_singletons
                        if not new:
                            return False
                        if new != d:
                            domains[cell] = new
                            changed = True
                # Hidden singles: value with exactly one possible cell.
                for v in range(1, n + 1):
                    bit = 1 << (v - 1)
                    homes = [cell for cell in unit if domains[cell] & bit]
                    if not homes:
                        return False
                    if len(homes) == 1 and domains[homes[0]] != bit:
                        domains[homes[0]] = bit
                        changed = True
        return True

    def search(self, domains):
        if not self.propagate(domains):
            return None
        # MRV: branch on the smallest domain with >1 candidate, breaking
        # ties toward the cell constraining the most unsolved peers (row,
        # column and inequality neighbours), which fails fastest.
        best, best_key = -1, None
        for cell, d in enumerate(domains):
            size = popcount(d)
            if size <= 1:
                continue
            degree = sum(1 for p in self.neighbours[cell]
                         if popcount(domains[p]) > 1)
            key = (size, -degree)
            if best_key is None or key < best_key:
                best, best_key = cell, key
        if best == -1:
            return domains  # every cell is a singleton: solved
        # Least-constraining value first: prefer values fewest peers want.
        def peer_demand(v):
            bit = 1 << (v - 1)
            return sum(1 for p in self.peers[best] if domains[p] & bit)

        for v in sorted(bits(domains[best]), key=peer_demand):
            trial = domains[:]
            trial[best] = 1 << (v - 1)
            solved = self.search(trial)
            if solved is not None:
                return solved
        return None

    def solve(self):
        solved = self.search(self.domains[:])
        if solved is None:
            raise ValueError("puzzle has no solution")
        n = self.n
        return [[solved[r * n + c].bit_length() for c in range(n)]
                for r in range(n)]


def parse_puzzles(text):
    """Parse the integer stream into (n, grid, constraints) tuples."""
    nums = [int(tok) for tok in text.split()]
    if not nums:
        return []
    puzzles = []

    def read_puzzle(pos):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        grid = []
        for _ in range(n):
            grid.append(nums[pos:pos + n])
            pos += n
        constraints = []
        for _ in range(k):
            constraints.append(tuple(nums[pos:pos + 4]))
            pos += 4
        return (n, grid, constraints), pos

    # Spec format: first integer is the puzzle count T.
    try:
        pos = 1
        for _ in range(nums[0]):
            puzzle, pos = read_puzzle(pos)
            puzzles.append(puzzle)
        if pos != len(nums):
            raise ValueError("trailing data")
        return puzzles
    except (IndexError, ValueError):
        pass
    # Fallback: a single puzzle with no leading T.
    puzzle, pos = read_puzzle(0)
    if pos != len(nums):
        raise ValueError("unrecognised input format")
    return [puzzle]


def solve_text(text):
    out_lines = []
    for n, grid, constraints in parse_puzzles(text):
        for row in Solver(n, grid, constraints).solve():
            out_lines.append(" ".join(str(v) for v in row))
    return "\n".join(out_lines) + ("\n" if out_lines else "")


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    batch = sorted(input_dir.glob("*.in")) if input_dir.is_dir() else []
    if batch:
        output_dir.mkdir(parents=True, exist_ok=True)
        for src in batch:
            result = solve_text(src.read_text())
            (output_dir / (src.stem + ".out")).write_text(result)
    else:
        sys.stdout.write(solve_text(sys.stdin.read()))


if __name__ == "__main__":
    main()
