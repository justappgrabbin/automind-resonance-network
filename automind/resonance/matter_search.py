"""AutoMind adaptive search over programmable matter.

You describe an issue in words. It becomes measurable targets on the sheet.
AutoMind's original search policy (draft / improve / debug / HPO, tree of nodes,
best-node selection) proposes sheet conditions; each proposal is written as code,
executed by AutoMind's own Interpreter, the sheet settles, and the settled pattern
is scored against the targets. The best conditions and their pattern are returned.

Reuses ExperienceAgent from search.py unchanged except for the planner, coder,
improver, verification artifact and cache - the same seams the native Resonance
search already uses.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any

from ..trajectory import Trajectory
from ..utils.config import _load_cfg, load_task_desc, prep_agent_workspace, prep_cfg, save_run
from ..utils.metric import MetricValue, WorstMetricValue
from .search import ExperienceAgent

APP_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = "matter.json"

# Words -> measurable targets (metric name, wanted value 0..1).
# Every metric is something the sheet actually measures in matter.measure().
VOCABULARY: list[tuple[tuple[str, ...], str, float]] = [
    (("order", "organiz", "structure", "stable", "stabil", "calm", "settle", "consistent", "routine"), "checker_order", 1.0),
    (("chaos", "disorder", "break", "loosen", "shake", "unstuck", "stuck", "rigid", "change"), "checker_order", 0.0),
    (("explore", "variety", "diverse", "options", "possibilit", "creative", "every direction", "all direction", "spread"), "direction_diversity", 1.0),
    (("focus", "align", "agree", "together", "one direction", "commit", "unite", "unify", "direction"), "dominant_fraction", 0.9),
    (("rest", "still", "neutral", "centre", "center", "pause", "flat", "quiet"), "centre_fraction", 0.8),
    (("tension", "stress", "strain", "pressure", "overwhelm", "burnout"), "energy_low", 1.0),
]


def read_issue(issue: str) -> dict[str, Any]:
    text = issue.lower()
    targets: dict[str, float] = {}
    matched: list[str] = []
    for words, metric, value in VOCABULARY:
        hit = next((w for w in words if re.search(r"\b" + re.escape(w), text)), None)
        if hit and metric not in targets:
            targets[metric] = value
            matched.append(hit)
    return {"issue": issue, "targets": targets, "matched_words": matched,
            "understood": bool(targets),
            "vocabulary": sorted({w for words, _, _ in VOCABULARY for w in words})}


def score(result: dict[str, Any], targets: dict[str, float]) -> dict[str, Any]:
    if not result.get("finite", False):
        return {"valid": False, "quality": 0.0, "reason": "simulation diverged"}
    parts = {}
    for metric, want in targets.items():
        if metric == "energy_low":
            got = 1.0 / (1.0 + max(result["energy_per_particle"], 0.0))
        else:
            got = result[metric]
        parts[metric] = {"wanted": want, "got": round(got, 4), "match": round(1 - min(abs(got - want), 1), 4)}
    quality = sum(p["match"] for p in parts.values()) / len(parts)
    return {"valid": True, "quality": round(quality, 4), "parts": parts}


def _seed(issue: str) -> int:
    return int.from_bytes(hashlib.sha256(issue.encode()).digest()[:4], "big")


DRAFTS = [  # spread across the regimes found when testing the sheet
    {"kT": 0.10, "lam": 0.0, "field": 0.0, "start": "checker"},
    {"kT": 0.30, "lam": 500.0, "field": 0.0, "start": "random"},
    {"kT": 0.30, "lam": 200.0, "field": 10.0, "start": "random"},
    {"kT": 0.40, "lam": 80.0, "field": 0.0, "start": "random"},
]
RANGES = {"kT": (0.0, 1.0), "lam": (0.0, 800.0), "field": (0.0, 20.0), "kappa": (0.1, 10.0)}


def _payload(conditions: dict, action: str) -> str:
    return json.dumps({"action": action, "conditions": conditions})


class MatterPlanner:
    def __init__(self, issue: str):
        self.issue = issue

    def step(self, draft_index: int = 0, **_: Any) -> str:
        base = dict(DRAFTS[draft_index % len(DRAFTS)])
        base.update({"kappa": 2.0, "field_direction": 1 + _seed(self.issue) % 12,
                     "steps": 1200, "seed": draft_index, "size": 24})
        return _payload(base, "draft")


class MatterCoder:
    """Writes each proposal as a runnable script; AutoMind's Interpreter executes it."""

    def __init__(self, interpreter):
        self.interpreter = interpreter

    def step(self, plan: str, **_: Any):
        conditions = json.loads(plan)["conditions"]
        code = (
            "import sys, json\n"
            f"sys.path.insert(0, {str(APP_ROOT)!r})\n"
            "from pathlib import Path\n"
            "from automind.resonance.matter import simulate\n"
            f"result = simulate({conditions!r})\n"
            f"out = Path('submission') / {ARTIFACT!r}\n"
            "out.parent.mkdir(parents=True, exist_ok=True)\n"
            "out.write_text(json.dumps(result))\n"
            "print(json.dumps({k: result[k] for k in ('checker_order','direction_diversity','dominant_fraction','centre_fraction','energy_per_particle')}))\n"
        )
        return code, self.interpreter.run(code)


class MatterImprover:
    """Moves the parent's conditions; debug resets to a safe draft; HPO runs longer."""

    def __init__(self, issue: str):
        self.issue = issue
        self.calls = 0

    def step(self, plan: str, code: str = "", exec_output: str = "", is_buggy=False, is_hpo=False, **_: Any):
        self.calls += 1
        parent = json.loads(plan)["conditions"]
        if is_buggy:
            fresh = dict(parent, **DRAFTS[0], steps=1200)
            return _payload(fresh, "debug"), False
        child = dict(parent)
        if is_hpo:
            child["steps"] = min(int(parent["steps"] * 2), 6000)
            return _payload(child, "hpo"), False
        h = _seed(self.issue + str(self.calls))
        key = ("kT", "lam", "field", "kappa", "field_direction", "start")[h % 6]
        if key == "field_direction":
            child[key] = 1 + (parent[key] + (h >> 8) % 11) % 12
        elif key == "start":
            child[key] = "random" if parent[key] == "checker" else "checker"
        else:
            lo, hi = RANGES[key]
            step = (hi - lo) * (0.08 + ((h >> 8) % 100) / 400)
            sign = 1 if (h >> 16) % 2 else -1
            child[key] = round(min(max(parent[key] + sign * step, lo), hi), 4)
        child["seed"] = parent.get("seed", 0) + 1
        return _payload(child, "improve"), False


class MatterAgent(ExperienceAgent):
    def __init__(self, task_desc, cfg, traj, *, issue: str, targets: dict[str, float]):
        super().__init__(task_desc, cfg, traj, resident={}, idea=issue, native=True)
        self.targets = targets
        self.planner = MatterPlanner(issue)
        self.coder = MatterCoder(self.interpreter)
        self.improver = MatterImprover(issue)
        self.papers_retriever = None   # matter search needs no paper/technique retrieval
        self.tricks_retriever = None
        self.analyzer = None

    def _verify(self, node, exec_result=None):
        if exec_result is not None:
            node.absorb_exec_result(exec_result)
        path = self.cfg.workspace_dir / "submission" / ARTIFACT
        if path.is_file():
            result = json.loads(path.read_text())
            evaluation = score(result, self.targets)
        else:
            evaluation = {"valid": False, "quality": 0.0, "reason": "no artifact written"}
        node.evaluation = evaluation
        node.analysis = json.dumps(evaluation)
        node.is_buggy = not evaluation["valid"]
        node.metric = MetricValue(evaluation["quality"], maximize=True) if evaluation["valid"] else WorstMetricValue()
        return node

    @staticmethod
    def _cache_node(workspace: Path, node, submission_name: str, solution_name: str):
        submission = workspace / submission_name
        solution = workspace / solution_name
        submission.mkdir(parents=True, exist_ok=True)
        solution.mkdir(parents=True, exist_ok=True)
        artifact = workspace / "submission" / ARTIFACT
        if artifact.is_file():
            shutil.copy(artifact, submission / ARTIFACT)
        (solution / "solution.py").write_text(node.code or "", encoding="utf-8")


def _save(cfg, traj) -> None:
    """AutoMind's save_run, unchanged, with one guard.

    Upstream save_run also dumps traj.filter_traj(); on longer searches that
    filtered copy can keep an improve_parent link into the full graph, whose
    parent/children links then recurse without end. The full trajectory is
    always written first by dump_json, so if the filtered dump fails we keep
    traj.json and record why the filtered copy is missing."""
    try:
        save_run(cfg, traj)
    except RecursionError:
        from ..utils import serialize
        cfg.log_dir.mkdir(parents=True, exist_ok=True)
        serialize.dump_json(traj, cfg.log_dir / "traj.json")
        (cfg.log_dir / "filtered_traj.missing.txt").write_text(
            "AutoMind filter_traj copy recursed during serialization; full traj.json is complete.")


class MatterSearch:
    def __init__(self, issue: str, root: str | Path):
        self.reading = read_issue(issue)
        root = Path(root).resolve()
        (root / "input").mkdir(parents=True, exist_ok=True)
        (root / "input" / "issue.json").write_text(json.dumps(self.reading))
        cfg = _load_cfg(use_cli_args=False)
        cfg.data_dir = str(root / "input")
        cfg.log_dir = str(root / "logs")
        cfg.workspace_dir = str(root / "workspaces")
        cfg.preprocess_data = False
        cfg.copy_data = True
        cfg.exp_name = "matter-search"
        cfg.goal = f"Find sheet conditions whose settled pattern meets these targets: {self.reading['targets']}. Issue: {issue}"
        cfg.eval = "Mean closeness of each measured sheet property to its target."
        for part in (cfg.agent.planner, cfg.agent.coder, cfg.agent.improver):
            part.model = "native-deterministic"
        cfg.agent.k_fold_validation = 1
        cfg.agent.search.num_drafts = len(DRAFTS)
        cfg.agent.search.trick_prob = 0.0
        cfg.agent.search.hpo_prob = 0.15
        cfg.agent.search.max_hpo_prob = 0.3
        self.cfg = prep_cfg(cfg)
        prep_agent_workspace(self.cfg)
        self.trajectory = Trajectory()
        self.agent = None
        if self.reading["understood"]:
            self.agent = MatterAgent(load_task_desc(self.cfg), self.cfg, self.trajectory,
                                     issue=issue, targets=self.reading["targets"])

    def run(self, steps: int = 10) -> dict[str, Any]:
        if self.agent is None:
            return {"understood": False, "reading": self.reading,
                    "message": "None of the issue's words map to something the sheet can measure yet; nothing was searched."}
        try:
            for _ in range(steps):
                self.agent.step()
                _save(self.cfg, self.trajectory)
        finally:
            self.agent.interpreter.cleanup_session()
        best = self.trajectory.get_best_node()
        path = self.cfg.workspace_dir / "best_submission" / ARTIFACT
        pattern = json.loads(path.read_text()) if path.is_file() else None
        history = [{"node": n.id, "action": json.loads(n.plan)["action"],
                    "conditions": json.loads(n.plan)["conditions"],
                    "quality": getattr(n, "evaluation", {}).get("quality")} for n in self.trajectory]
        return {
            "understood": True,
            "reading": {k: self.reading[k] for k in ("issue", "targets", "matched_words")},
            "steps": self.agent.current_step,
            "actions": self.agent.action_history,
            "best_quality": getattr(best, "evaluation", {}).get("quality") if best else None,
            "best_evaluation": getattr(best, "evaluation", None) if best else None,
            "best_conditions": pattern["conditions"] if pattern else None,
            "pattern": pattern,
            "history": history,
            "boundary": "The solution is a physical configuration of the sheet that meets the measured targets; it is not life guidance.",
        }
