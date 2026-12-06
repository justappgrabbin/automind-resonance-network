"""Programmable matter: Hanakata's puckered sheet, ported, with thirteen unit positions.

Faithful part (from sources/programmable-matter, planar-sheet/npt/puckers/afm/48/in.sheet_npt.py):
  * exact lattice topology from the original GSD start files (bonds A/C/D, dihedrals),
  * kstretch = 100, kappa = 2, frac = 0.1, pucker height 0.45, AFM checker start,
  * HOOMD md.bond.harmonic  V = k/2 (r - r0)^2 with r0_A = 1, r0_B = sqrt 2,
    r0_C = 1 + frac, r0_D = sqrt(2 + 2 frac + frac^2),
  * HOOMD md.dihedral.harmonic with d = 1, n = 1:  V = k/2 (1 + cos phi).
Deliberate differences, stated: Langevin dynamics in a fixed periodic box (the
original runs FIRE relaxation then NPT, letting the box change size), and NumPy
instead of HOOMD so it runs on a phone-class CPU.

Additions (not in the original, each can be switched off by setting it to zero):
  * thirteen positions per pucker unit: the centre plus the twelve icosahedron
    vertices, oriented so two of them are the original up/down puckers;
    a well term  lam * |u - w|^2  pulls the unit displacement u toward the nearest;
  * an external field  -field * (u . d)  along one of the twelve directions d,
    the role curvature plays in Plummer, Hanakata & Nelson (2022).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field as dc_field, asdict
from pathlib import Path

import numpy as np

DATA = Path(__file__).with_name("data")

KSTRETCH = 100.0
FRAC = 0.1
HEIGHT = 0.45
R0 = np.array([1.0, math.sqrt(2.0), 1.0 + FRAC, math.sqrt(2 + 2 * FRAC + FRAC * FRAC)])


def icosahedron_directions() -> np.ndarray:
    """Twelve unit vectors; index 0 is +z (original 'up'), index 11 is -z ('down')."""
    zr, rr = 1 / math.sqrt(5), 2 / math.sqrt(5)
    dirs = [[0.0, 0.0, 1.0]]
    dirs += [[rr * math.cos(2 * math.pi * k / 5), rr * math.sin(2 * math.pi * k / 5), zr] for k in range(5)]
    dirs += [[rr * math.cos(2 * math.pi * (k + .5) / 5), rr * math.sin(2 * math.pi * (k + .5) / 5), -zr] for k in range(5)]
    dirs.append([0.0, 0.0, -1.0])
    return np.array(dirs)


ICO = icosahedron_directions()
WELLS = np.vstack([np.zeros(3), ICO * HEIGHT])  # position 0 = centre, 1..12 = directions


@dataclass
class Conditions:
    kT: float = 0.10
    kappa: float = 2.0
    lam: float = 0.0
    field: float = 0.0
    field_direction: int = 1      # 1..12, which icosahedron direction the field favours
    start: str = "checker"        # "checker" (original) or "random"
    steps: int = 1500
    seed: int = 0
    size: int = 24

    def clean(self) -> "Conditions":
        self.kT = float(min(max(self.kT, 0.0), 1.0))
        self.kappa = float(min(max(self.kappa, 0.1), 10.0))
        self.lam = float(min(max(self.lam, 0.0), 800.0))
        self.field = float(min(max(self.field, 0.0), 20.0))
        self.field_direction = int(min(max(int(self.field_direction), 1), 12))
        self.start = self.start if self.start in ("checker", "random") else "checker"
        self.steps = int(min(max(int(self.steps), 100), 20000))
        self.size = 48 if int(self.size) == 48 else 24
        return self


class Sheet:
    def __init__(self, size: int = 24):
        topo = json.loads((DATA / f"matter_square{size}.json").read_text())
        self.L = topo["L"]
        self.ij = np.array(topo["ij"], dtype=int)
        b = np.array(topo["bonds"], dtype=int)
        self.ba, self.bb, self.r0 = b[:, 0], b[:, 1], R0[b[:, 2]]
        d = np.array(topo["dihedrals"], dtype=int)
        self.d1, self.d2, self.d3, self.d4 = d.T
        self.N = len(self.ij)
        self.puck = np.where((self.ij[:, 0] % 2 == 0) & (self.ij[:, 1] % 2 == 0))[0]
        # each pucker unit's four edge neighbours are its type-C bonds
        nb = {int(p): [] for p in self.puck}
        for a, c, t in b:
            if t == 2:
                if a in nb: nb[int(a)].append(int(c))
                if c in nb: nb[int(c)].append(int(a))
        self.nbr = np.array([nb[int(p)] for p in self.puck])
        self.parity = np.where(((self.ij[self.puck, 0] // 2 + self.ij[self.puck, 1] // 2) % 2) == 0, 1.0, -1.0)

    def mi(self, d):
        d[..., :2] -= self.L * np.round(d[..., :2] / self.L)
        return d

    def displacement(self, X):
        """Unit displacement u: pucker position minus the mean of its four neighbours."""
        rel = self.mi(X[self.nbr] - X[self.puck][:, None, :])
        return -rel.mean(axis=1)

    def forces(self, X, c: Conditions):
        F = np.zeros_like(X)
        r = self.mi(X[self.bb] - X[self.ba])
        rl = np.linalg.norm(r, axis=1)
        dr = rl - self.r0
        E = 0.5 * KSTRETCH * np.sum(dr * dr)
        fb = (-KSTRETCH * dr / rl)[:, None] * r
        np.add.at(F, self.bb, fb); np.add.at(F, self.ba, -fb)
        b1 = self.mi(X[self.d2] - X[self.d1]); b2 = self.mi(X[self.d3] - X[self.d2]); b3 = self.mi(X[self.d4] - X[self.d3])
        m = np.cross(b1, b2); n = np.cross(b2, b3)
        m2 = np.einsum("ij,ij->i", m, m); n2 = np.einsum("ij,ij->i", n, n)
        b2l = np.linalg.norm(b2, axis=1)
        ok = (m2 > 1e-12) & (n2 > 1e-12)
        phi = np.arctan2(b2l * np.einsum("ij,ij->i", b1, n), np.einsum("ij,ij->i", m, n))
        E += np.sum(0.5 * c.kappa * (1 + np.cos(phi[ok])))
        dV = np.where(ok, -0.5 * c.kappa * np.sin(phi), 0.0)
        f1 = (dV * b2l / np.where(ok, m2, 1))[:, None] * m
        f4 = (-dV * b2l / np.where(ok, n2, 1))[:, None] * n
        bb = b2l * b2l
        p = (np.einsum("ij,ij->i", b1, b2) / bb)[:, None]
        q = (np.einsum("ij,ij->i", b3, b2) / bb)[:, None]
        np.add.at(F, self.d1, f1); np.add.at(F, self.d4, f4)
        np.add.at(F, self.d2, (-p - 1) * f1 + q * f4)
        np.add.at(F, self.d3, (-q - 1) * f4 + p * f1)
        u = self.displacement(X)
        state = np.argmin(((u[:, None, :] - WELLS[None]) ** 2).sum(-1), axis=1)
        fu = np.zeros_like(u)
        if c.lam > 0:
            e = u - WELLS[state]
            E += c.lam * np.sum(e * e)
            fu += -2 * c.lam * e
        if c.field > 0:
            dvec = ICO[c.field_direction - 1]
            E += -c.field * np.sum(u @ dvec)
            fu += c.field * dvec
        if c.lam > 0 or c.field > 0:
            np.add.at(F, self.puck, fu)
            np.add.at(F, self.nbr.ravel(), np.repeat(-fu / 4, 4, axis=0))
        return F, E, u, state

    def initial(self, c: Conditions, rng):
        X = np.zeros((self.N, 3))
        X[:, :2] = self.ij
        if c.start == "random":
            pick = rng.integers(1, 13, size=len(self.puck))
            X[self.puck] += WELLS[pick]
        else:
            X[self.puck, 2] = HEIGHT * self.parity
        return X

    def run(self, c: Conditions, dt: float = 0.005, gamma: float = 1.0):
        c.clean()
        rng = np.random.default_rng(c.seed)
        X = self.initial(c, rng)
        V = np.zeros_like(X)
        F, E, u, state = self.forces(X, c)
        noise = math.sqrt(2 * gamma * c.kT * dt)
        for _ in range(c.steps):
            V += dt * (F - gamma * V) + noise * rng.standard_normal(X.shape)
            X += dt * V
            X[:, :2] %= self.L
            F, E, u, state = self.forces(X, c)
            if not np.isfinite(E):
                break
        return measure(self, X, E, u, state, c)


def measure(sheet: Sheet, X, E, u, state, c: Conditions) -> dict:
    n = len(sheet.puck)
    counts = np.bincount(state, minlength=13)
    dirs = counts[1:]
    pdir = dirs / max(dirs.sum(), 1)
    entropy = float(-(pdir[pdir > 0] * np.log(pdir[pdir > 0])).sum() / math.log(12)) if dirs.sum() else 0.0
    return {
        "finite": bool(np.isfinite(E)),
        "energy_per_particle": float(E / sheet.N),
        "checker_order": float(abs(np.mean(np.sign(u[:, 2]) * sheet.parity))),
        "centre_fraction": float(counts[0] / n),
        "direction_diversity": entropy,
        "dominant_fraction": float(dirs.max() / n),
        "dominant_position": int(np.argmax(dirs) + 1),
        "occupancy": counts.tolist(),
        "grid": _grid(sheet, state),
        "conditions": asdict(c),
    }


def _grid(sheet: Sheet, state) -> list[list[int]]:
    """Unit positions laid out on the sheet: rows of the pucker lattice, values 0..12."""
    half = sheet.L // 2
    g = [[0] * half for _ in range(half)]
    for k, p in enumerate(sheet.puck):
        i, j = sheet.ij[p]
        g[j // 2][i // 2] = int(state[k])
    return g


_SHEETS: dict[int, Sheet] = {}


def simulate(conditions: dict | Conditions) -> dict:
    c = conditions if isinstance(conditions, Conditions) else Conditions(**conditions)
    c.clean()
    if c.size not in _SHEETS:
        _SHEETS[c.size] = Sheet(c.size)
    return _SHEETS[c.size].run(c)
