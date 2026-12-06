"""Export the exact lattice topology from Hanakata's GSD start files into JSON.

Run once (requires the `gsd` package): python3 scripts/export_matter_topology.py
"""
import json
import sys
from pathlib import Path

import gsd.hoomd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources/programmable-matter/phase-transitions/lattice-configurations/square-sheets"
OUT = ROOT / "automind/resonance/data"

for size in (24, 48):
    frame = gsd.hoomd.open(str(SRC / f"init_pbc_square{size}_sp2_checker.gsd"), "r")[0]
    pos = frame.particles.position
    ij = [[int(round(x + size / 2)) % size, int(round(y + size / 2)) % size] for x, y, _ in pos]
    bonds = [[int(a), int(b), int(t)] for (a, b), t in zip(frame.bonds.group, frame.bonds.typeid)]
    dih = [[int(v) for v in g] for g in frame.dihedrals.group]
    (OUT / f"matter_square{size}.json").write_text(
        json.dumps({"L": size, "source": f"init_pbc_square{size}_sp2_checker.gsd", "ij": ij, "bonds": bonds, "dihedrals": dih},
                   separators=(",", ":")))
    print(size, len(ij), len(bonds), len(dih), file=sys.stderr)
