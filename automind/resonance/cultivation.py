"""Deterministic, consent-enabled self-cultivation driven by observed outcomes.

The policy may propose the next practice, never its observation. Predictions remain
immutable and external source access remains governed by SourceAccess separately.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import threading
import time

from .integrations import cabinet_context, retrieve_verified_evidence, sage_context
from .source_access import COMMITS

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "sources" / "mylife-vault"
SOURCE = "mylife-autonomous-cultivation"

PROTOCOLS = {
    1: {
        "name": "Body OS", "anchor": "Layer 1. 신체 OS", "title": "Baseline before demand",
        "target": "complete the small baseline action", "alternative": "skip the baseline action",
        "prompts": [
            "Before focused work, choose whether to complete a 10-minute walk, sunlight break, or water pause.",
            "When energy dips, choose whether to complete the small baseline action before continuing.",
            "At the next transition, choose the baseline action or skip it and record what happened.",
        ],
    },
    2: {
        "name": "Crisis OS", "anchor": "Layer 2. 위기 OS", "title": "Space before impulse",
        "target": "pause before acting", "alternative": "act immediately",
        "prompts": [
            "A message provokes an urge to answer now. Choose a STOP/breath pause or immediate action.",
            "A small purchase or commitment feels urgent. Choose a 30-minute delay or act immediately.",
            "Write the impulse in a note before deciding. Choose the pause or immediate action.",
        ],
    },
    3: {
        "name": "Time OS", "anchor": "Layer 3. 시간 OS", "title": "One protected block",
        "target": "protect one focus block", "alternative": "fragment the focus block",
        "prompts": [
            "Choose one quarter-goal task and protect a short focus block, or split attention across inputs.",
            "When a notification arrives during the block, preserve the block or switch immediately.",
            "At the evening review, record whether the protected block happened or fragmented.",
        ],
    },
    4: {
        "name": "Relationship OS", "anchor": "Layer 4. 관계 OS", "title": "Signal before pressure",
        "target": "share the concern early", "alternative": "wait until pressure builds",
        "prompts": [
            "A commitment is becoming uncertain. Share that early or wait until the deadline.",
            "A small concern appears in a relationship. Name it calmly or hold it until pressure builds.",
            "Before promising something, check future capacity and communicate honestly or overcommit.",
        ],
    },
    5: {
        "name": "Decision OS", "anchor": "Layer 5. 결정 OS", "title": "Decisions with a holding period",
        "target": "write and revisit the decision", "alternative": "decide immediately",
        "prompts": [
            "A reversible but emotional choice appears. Write the reasons and revisit it, or decide now.",
            "Check the choice against the quarter goal and opportunity cost before revisiting it.",
            "If available, discuss it with the named sounding board; record the later decision or immediate one.",
        ],
    },
    6: {
        "name": "Identity OS", "anchor": "Layer 6. 정체성 OS", "title": "Values over applause",
        "target": "choose the value-aligned action", "alternative": "choose external approval",
        "prompts": [
            "Compare two actions: one fits the stated north star, the other mainly brings recognition.",
            "Ask whether the action still matters without status, then record the choice.",
            "Review one completed action against the north star and choose the next value-aligned step or approval-seeking step.",
        ],
    },
}


class CultivationService:
    def __init__(self, store):
        self.store = store
        self.interval = float(os.environ.get("RESONANCE_CULTIVATION_INTERVAL", "60"))
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.last_tick: float | None = None
        self.last_errors: dict[str, str] = {}

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._loop, name="resonance-cultivation", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=3)

    def _loop(self) -> None:
        while not self.stop_event.is_set():
            self.run_due()
            self.stop_event.wait(max(0.2, self.interval))

    def run_due(self) -> None:
        self.last_tick = time.time()
        for resident in self.store.list_residents():
            profile = self.store.cultivation_profile(resident["id"])
            if profile and profile["enabled"]:
                try:
                    self.run_cycle(resident["id"], "background-review")
                except Exception as error:  # keep other residents running; expose the failure
                    self.last_errors[resident["id"]] = f"{type(error).__name__}: {error}"

    def runtime(self) -> dict:
        return {
            "running": bool(self.thread and self.thread.is_alive()),
            "interval_seconds": self.interval,
            "last_tick": self.last_tick,
            "policy": "deterministic outcome-driven; no model call claimed",
            "errors": dict(self.last_errors),
        }

    @staticmethod
    def _default_profile(resident_id: str) -> dict:
        return {
            "resident_id": resident_id, "enabled": False, "initial_layer": 2,
            "north_star": "", "quarter_goal": "", "current_pattern": "",
            "risk_signal": "", "sounding_board": "", "updated_at": None,
        }

    def state(self, resident_id: str) -> dict:
        self.store.get_resident(resident_id)
        profile = self.store.cultivation_profile(resident_id) or self._default_profile(resident_id)
        predictions = [p for p in self.store.list_predictions(resident_id) if p["basis"].get("source") == SOURCE]
        current = next((p for p in predictions if not p.get("outcome")), None)
        return {
            "profile": profile, "current_prediction": current,
            "cycles": self.store.list_cultivation_cycles(resident_id),
            "layers": [{"layer": layer, "name": value["name"], "title": value["title"]} for layer, value in PROTOCOLS.items()],
            "runtime": self.runtime(),
        }

    def save_profile(self, resident_id: str, value: dict) -> dict:
        previous = self.store.cultivation_profile(resident_id)
        profile = self.store.save_cultivation_profile(resident_id, value)
        if profile["enabled"]:
            trigger = "cultivation-enabled" if not previous or not previous["enabled"] else "profile-updated"
            self.run_cycle(resident_id, trigger)
        return self.state(resident_id)

    def review_outcome(self, resident_id: str) -> dict | None:
        profile = self.store.cultivation_profile(resident_id)
        if profile and profile["enabled"]:
            return self.run_cycle(resident_id, "observed-outcome")
        return None

    def _source_context(self, resident: dict, profile: dict, protocol: dict) -> dict:
        life_os = (SOURCE_ROOT / "templates" / "life_os.md").read_text(encoding="utf-8")
        roadmap = (SOURCE_ROOT / "templates" / "roadmap.md").read_text(encoding="utf-8")
        marker = f"## {protocol['anchor']}"
        section = life_os.split(marker, 1)[1].split("\n## Layer", 1)[0] if marker in life_os else ""
        ideas = self.store.list_ideas(resident["id"])
        for log in self.store.list_daily_logs(resident["id"]):
            if log.get("note"):
                ideas.append({
                    "id": f"daily-log-{log['id']}", "raw_text": log["note"],
                    "created_at": log["updated_at"],
                })
        for key in ("north_star", "quarter_goal", "current_pattern", "risk_signal"):
            if profile.get(key):
                ideas.append({"id": f"profile-{key}", "raw_text": profile[key], "created_at": profile["updated_at"]})
        query = profile.get("current_pattern") or profile.get("quarter_goal") or protocol["title"]
        evidence = retrieve_verified_evidence(ideas, resident["id"], query)
        return {
            "mylife": {
                "commit": COMMITS["mylife-vault"], "anchor": protocol["anchor"],
                "life_os_sha256": hashlib.sha256(life_os.encode()).hexdigest(),
                "roadmap_sha256": hashlib.sha256(roadmap.encode()).hexdigest(),
                "section_bytes": len(section.encode("utf-8")),
            },
            "evidence": evidence,
            "cabinet": cabinet_context(query),
            "sage": sage_context(query),
        }

    def run_cycle(self, resident_id: str, trigger: str) -> dict:
        with self.lock:
            resident = self.store.get_resident(resident_id)
            profile = self.store.cultivation_profile(resident_id)
            if not profile or not profile["enabled"]:
                return self.state(resident_id)
            predictions = [p for p in self.store.list_predictions(resident_id) if p["basis"].get("source") == SOURCE]
            open_prediction = next((p for p in predictions if not p.get("outcome")), None)
            if open_prediction:
                decision = {
                    "reason": "A cultivation prediction is still awaiting human observation; no duplicate or self-observation created.",
                    "layer": open_prediction["basis"]["layer"], "dose": open_prediction["basis"]["dose"],
                    "policy": SOURCE,
                }
                previous = self.store.list_cultivation_cycles(resident_id, limit=1)
                if previous and previous[0]["prediction_id"] == open_prediction["id"] and previous[0]["status"] == "waiting_for_observation":
                    return previous[0]
                self.store.create_cultivation_cycle(resident_id, trigger, "waiting_for_observation", decision, open_prediction["id"])
                self.last_errors.pop(resident_id, None)
                return self.state(resident_id)

            latest = predictions[0] if predictions else None
            if not latest:
                layer, dose = profile["initial_layer"], 2
                reason = "Initial opt-in cycle uses the selected MyLife layer."
            else:
                previous_basis = latest["basis"]
                layer, dose = previous_basis["layer"], previous_basis["dose"]
                outcome = latest["outcome"]["status"]
                if outcome == "supported":
                    layer = min(6, layer + 1)
                    dose = min(3, dose + 1)
                    reason = "Supported observation advances at most one layer; the next prediction is still untested."
                elif outcome == "contradicted":
                    dose = max(1, dose - 1)
                    reason = "Contradicted observation retains the layer and reduces practice dose; no personality conclusion is drawn."
                else:
                    reason = "Inconclusive observation repeats the layer and dose for another observation."

            protocol = PROTOCOLS[layer]
            sources = self._source_context(resident, profile, protocol)
            basis = {
                "source": SOURCE, "policy": "deterministic outcome-driven; no model call claimed",
                "layer": layer, "layer_name": protocol["name"], "dose": dose,
                "idea": profile.get("quarter_goal") or profile.get("current_pattern") or protocol["title"],
                "resident_id": resident_id, "mylife_vault": sources["mylife"],
                "evidence_verified": sources["evidence"]["verified"],
                "evidence_source_ids": [item["sourceId"] for item in sources["evidence"]["evidence"]],
                "decision_cabinet_knowledge_ids": sources["cabinet"]["knowledge_ids"],
                "sage_coach_skill": (sources["sage"] or {}).get("skill"),
                "bazi_coordinate_present": "bazi" in resident["chart"],
            }
            statement = f"In three {protocol['name']} situations, {resident['name']} will select '{protocol['target']}' on at least 60% of rounds."
            design = {
                "prediction": {
                    "statement": statement, "target_option": protocol["target"],
                    "operator": ">=", "expected_value": 0.6, "basis": basis,
                },
                "experience": {
                    "title": f"MyLife L{layer} · {protocol['title']}", "kind": "cultivation-practice",
                    "config": {
                        "rounds": 3,
                        "instructions": "Respond with what you actually did or would do. There is no preferred answer; the system cannot observe your life outside this record.",
                        "options": [protocol["target"], protocol["alternative"]],
                        "prompts": protocol["prompts"],
                    },
                },
            }
            saved = self.store.add_design(resident_id, None, design)
            decision = {
                "reason": reason, "layer": layer, "dose": dose, "policy": SOURCE,
                "source_provenance": {key: basis[key] for key in (
                    "mylife_vault", "evidence_verified", "evidence_source_ids",
                    "decision_cabinet_knowledge_ids", "sage_coach_skill", "bazi_coordinate_present")},
            }
            self.store.create_cultivation_cycle(resident_id, trigger, "experience_prerecorded", decision, saved["prediction"]["id"])
            self.last_errors.pop(resident_id, None)
            return self.state(resident_id)
