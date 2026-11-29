"""SQLite persistence for the additive Resonance Network layer."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def loads(value: str | None) -> Any:
    return json.loads(value) if value else None


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS residents (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, birth_date TEXT NOT NULL,
                    birth_time TEXT NOT NULL, place TEXT NOT NULL, chart_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ideas (
                    id TEXT PRIMARY KEY, resident_id TEXT NOT NULL REFERENCES residents(id),
                    raw_text TEXT NOT NULL, engine TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS predictions (
                    id TEXT PRIMARY KEY, resident_id TEXT NOT NULL REFERENCES residents(id),
                    idea_id TEXT REFERENCES ideas(id), statement TEXT NOT NULL,
                    target_option TEXT NOT NULL, operator TEXT NOT NULL,
                    expected_value REAL NOT NULL, basis_json TEXT NOT NULL,
                    created_at TEXT NOT NULL, immutable_hash TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS experiences (
                    id TEXT PRIMARY KEY, prediction_id TEXT NOT NULL REFERENCES predictions(id),
                    title TEXT NOT NULL, kind TEXT NOT NULL, config_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, experience_id TEXT NOT NULL REFERENCES experiences(id),
                    resident_id TEXT NOT NULL REFERENCES residents(id),
                    started_at TEXT NOT NULL, completed_at TEXT
                );
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
                    sequence INTEGER NOT NULL, event_type TEXT NOT NULL, payload_json TEXT NOT NULL,
                    client_time TEXT, recorded_at TEXT NOT NULL,
                    UNIQUE(session_id, sequence)
                );
                CREATE TABLE IF NOT EXISTS outcomes (
                    id TEXT PRIMARY KEY, prediction_id TEXT NOT NULL REFERENCES predictions(id),
                    session_id TEXT UNIQUE NOT NULL REFERENCES sessions(id),
                    observed_value REAL NOT NULL, status TEXT NOT NULL,
                    summary TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS predictions_are_immutable
                BEFORE UPDATE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS predictions_cannot_be_deleted
                BEFORE DELETE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions are immutable'); END;
                CREATE TABLE IF NOT EXISTS cultivation_profiles (
                    resident_id TEXT PRIMARY KEY REFERENCES residents(id),
                    enabled INTEGER NOT NULL DEFAULT 0,
                    initial_layer INTEGER NOT NULL DEFAULT 2,
                    north_star TEXT NOT NULL DEFAULT '',
                    quarter_goal TEXT NOT NULL DEFAULT '',
                    current_pattern TEXT NOT NULL DEFAULT '',
                    risk_signal TEXT NOT NULL DEFAULT '',
                    sounding_board TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS cultivation_cycles (
                    id TEXT PRIMARY KEY,
                    resident_id TEXT NOT NULL REFERENCES residents(id),
                    trigger_source TEXT NOT NULL,
                    status TEXT NOT NULL,
                    layer INTEGER,
                    dose INTEGER,
                    prediction_id TEXT REFERENCES predictions(id),
                    decision_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def create_resident(self, name: str, birth_date: str, birth_time: str, place: str, chart: dict) -> dict:
        resident = {
            "id": uuid.uuid4().hex, "name": name.strip(), "birth_date": birth_date,
            "birth_time": birth_time, "place": place, "chart": chart, "created_at": now(),
        }
        with self.connect() as db:
            db.execute(
                "INSERT INTO residents VALUES (?,?,?,?,?,?,?)",
                (resident["id"], resident["name"], birth_date, birth_time, place, dumps(chart), resident["created_at"]),
            )
        return resident

    def _resident(self, row: sqlite3.Row) -> dict:
        result = dict(row)
        result["chart"] = loads(result.pop("chart_json"))
        return result

    def list_residents(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM residents ORDER BY created_at").fetchall()
        return [self._resident(row) for row in rows]

    def get_resident(self, resident_id: str) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT * FROM residents WHERE id=?", (resident_id,)).fetchone()
        if not row:
            raise KeyError("Resident not found")
        return self._resident(row)

    def create_idea(self, resident_id: str, text: str, engine: str) -> dict:
        idea = {"id": uuid.uuid4().hex, "resident_id": resident_id, "raw_text": text.strip(), "engine": engine, "created_at": now()}
        with self.connect() as db:
            db.execute("INSERT INTO ideas VALUES (?,?,?,?,?)", tuple(idea.values()))
        return idea

    def list_ideas(self, resident_id: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM ideas WHERE resident_id=? ORDER BY created_at", (resident_id,)).fetchall()
        return [dict(row) for row in rows]

    def create_prediction(self, resident_id: str, idea_id: str | None, specification: dict) -> dict:
        prediction = {
            "id": uuid.uuid4().hex, "resident_id": resident_id, "idea_id": idea_id,
            "statement": specification["statement"], "target_option": specification["target_option"],
            "operator": specification.get("operator", ">="),
            "expected_value": float(specification.get("expected_value", 0.5)),
            "basis": specification["basis"], "created_at": now(),
        }
        canonical = dumps({key: value for key, value in prediction.items() if key != "id"})
        prediction["immutable_hash"] = hashlib.sha256(canonical.encode()).hexdigest()
        with self.connect() as db:
            db.execute(
                "INSERT INTO predictions VALUES (?,?,?,?,?,?,?,?,?,?)",
                (prediction["id"], resident_id, idea_id, prediction["statement"], prediction["target_option"],
                 prediction["operator"], prediction["expected_value"], dumps(prediction["basis"]),
                 prediction["created_at"], prediction["immutable_hash"]),
            )
        return prediction

    def create_experience(self, prediction_id: str, specification: dict) -> dict:
        experience = {
            "id": uuid.uuid4().hex, "prediction_id": prediction_id,
            "title": specification["title"], "kind": specification.get("kind", "choice-field"),
            "config": specification["config"], "created_at": now(),
        }
        with self.connect() as db:
            db.execute(
                "INSERT INTO experiences VALUES (?,?,?,?,?,?)",
                (experience["id"], prediction_id, experience["title"], experience["kind"], dumps(experience["config"]), experience["created_at"]),
            )
        return experience

    def add_design(self, resident_id: str, idea_id: str | None, specification: dict) -> dict:
        prediction = self.create_prediction(resident_id, idea_id, specification["prediction"])
        experience = self.create_experience(prediction["id"], specification["experience"])
        return {"prediction": prediction, "experience": experience}

    def list_predictions(self, resident_id: str | None = None) -> list[dict]:
        query = """
            SELECT p.*, e.id AS experience_id, e.title, e.kind, e.config_json,
                   o.observed_value, o.status, o.summary
            FROM predictions p JOIN experiences e ON e.prediction_id=p.id
            LEFT JOIN outcomes o ON o.prediction_id=p.id
        """
        params: tuple = ()
        if resident_id:
            query += " WHERE p.resident_id=?"
            params = (resident_id,)
        query += " ORDER BY p.created_at DESC"
        with self.connect() as db:
            rows = db.execute(query, params).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["basis"] = loads(item.pop("basis_json"))
            item["experience"] = {
                "id": item.pop("experience_id"), "title": item.pop("title"),
                "kind": item.pop("kind"), "config": loads(item.pop("config_json")),
            }
            item["outcome"] = None
            if item.get("observed_value") is not None:
                item["outcome"] = {"observed_value": item["observed_value"], "status": item["status"], "summary": item["summary"]}
            for key in ("observed_value", "status", "summary"):
                item.pop(key, None)
            results.append(item)
        return results

    def start_session(self, experience_id: str, resident_id: str) -> dict:
        session = {"id": uuid.uuid4().hex, "experience_id": experience_id, "resident_id": resident_id, "started_at": now()}
        with self.connect() as db:
            exists = db.execute(
                "SELECT 1 FROM experiences e JOIN predictions p ON p.id=e.prediction_id WHERE e.id=? AND p.resident_id=?",
                (experience_id, resident_id),
            ).fetchone()
            if not exists:
                raise KeyError("Experience does not belong to this resident")
            db.execute("INSERT INTO sessions(id,experience_id,resident_id,started_at) VALUES (?,?,?,?)", tuple(session.values()))
        return session

    def add_event(self, session_id: str, sequence: int, event_type: str, payload: dict, client_time: str | None) -> dict:
        event = {"id": uuid.uuid4().hex, "recorded_at": now()}
        with self.connect() as db:
            db.execute(
                "INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                (event["id"], session_id, sequence, event_type, dumps(payload), client_time, event["recorded_at"]),
            )
        return event

    def complete_session(self, session_id: str) -> dict:
        with self.connect() as db:
            row = db.execute(
                """SELECT s.id, s.resident_id, p.id AS prediction_id, p.target_option,
                          p.operator, p.expected_value, e.config_json
                   FROM sessions s JOIN experiences e ON e.id=s.experience_id
                   JOIN predictions p ON p.id=e.prediction_id WHERE s.id=?""", (session_id,),
            ).fetchone()
            if not row:
                raise KeyError("Session not found")
            events = db.execute(
                "SELECT payload_json FROM events WHERE session_id=? AND event_type='choice' ORDER BY sequence", (session_id,),
            ).fetchall()
            config = loads(row["config_json"])
            expected_rounds = int(config.get("rounds", 5))
            choices = [loads(event[0]) for event in events]
            target_count = sum(choice.get("option") == row["target_option"] for choice in choices)
            observed = target_count / len(choices) if choices else 0.0
            enough = len(choices) >= expected_rounds
            comparisons = {">=": observed >= row["expected_value"], "<=": observed <= row["expected_value"], "==": observed == row["expected_value"]}
            status = comparisons.get(row["operator"], False) if enough else None
            status = "inconclusive" if status is None else ("supported" if status else "contradicted")
            summary = f"{target_count} of {len(choices)} choices matched {row['target_option']}; observed proportion {observed:.3f}."
            outcome = {"id": uuid.uuid4().hex, "prediction_id": row["prediction_id"], "session_id": session_id,
                       "observed_value": observed, "status": status, "summary": summary, "created_at": now()}
            db.execute("UPDATE sessions SET completed_at=? WHERE id=?", (outcome["created_at"], session_id))
            db.execute("INSERT INTO outcomes VALUES (?,?,?,?,?,?,?)", tuple(outcome.values()))
        return outcome

    def cultivation_profile(self, resident_id: str) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM cultivation_profiles WHERE resident_id=?", (resident_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["enabled"] = bool(result["enabled"])
        return result

    def save_cultivation_profile(self, resident_id: str, profile: dict) -> dict:
        self.get_resident(resident_id)
        value = {
            "resident_id": resident_id,
            "enabled": int(bool(profile.get("enabled", False))),
            "initial_layer": max(1, min(6, int(profile.get("initial_layer", 2)))),
            "north_star": str(profile.get("north_star", "")).strip(),
            "quarter_goal": str(profile.get("quarter_goal", "")).strip(),
            "current_pattern": str(profile.get("current_pattern", "")).strip(),
            "risk_signal": str(profile.get("risk_signal", "")).strip(),
            "sounding_board": str(profile.get("sounding_board", "")).strip(),
            "updated_at": now(),
        }
        with self.connect() as db:
            db.execute(
                """INSERT INTO cultivation_profiles VALUES(:resident_id,:enabled,:initial_layer,:north_star,
                   :quarter_goal,:current_pattern,:risk_signal,:sounding_board,:updated_at)
                   ON CONFLICT(resident_id) DO UPDATE SET enabled=:enabled,initial_layer=:initial_layer,
                   north_star=:north_star,quarter_goal=:quarter_goal,current_pattern=:current_pattern,
                   risk_signal=:risk_signal,sounding_board=:sounding_board,updated_at=:updated_at""",
                value,
            )
        return self.cultivation_profile(resident_id)

    def create_cultivation_cycle(self, resident_id: str, trigger_source: str, status: str,
                                 decision: dict, prediction_id: str | None = None) -> dict:
        cycle = {
            "id": uuid.uuid4().hex, "resident_id": resident_id, "trigger_source": trigger_source,
            "status": status, "layer": decision.get("layer"), "dose": decision.get("dose"),
            "prediction_id": prediction_id, "decision": decision, "created_at": now(),
        }
        with self.connect() as db:
            db.execute(
                "INSERT INTO cultivation_cycles VALUES(?,?,?,?,?,?,?,?,?)",
                (cycle["id"], resident_id, trigger_source, status, cycle["layer"], cycle["dose"],
                 prediction_id, dumps(decision), cycle["created_at"]),
            )
        return cycle

    def list_cultivation_cycles(self, resident_id: str, limit: int = 30) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM cultivation_cycles WHERE resident_id=? ORDER BY created_at DESC LIMIT ?",
                              (resident_id, limit)).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["decision"] = loads(item.pop("decision_json"))
            results.append(item)
        return results

    def network(self) -> dict:
        residents = self.list_residents()
        nodes = [{"id": r["id"], "name": r["name"], "place": r["chart"]["location"]["resolved"]} for r in residents]
        edges = []
        for left_index, left in enumerate(residents):
            left_gates = {p["gate"] for p in left["chart"]["personality"].values()}
            left_gates |= {p["gate"] for p in left["chart"]["design"].values()}
            for right in residents[left_index + 1:]:
                right_gates = {p["gate"] for p in right["chart"]["personality"].values()}
                right_gates |= {p["gate"] for p in right["chart"]["design"].values()}
                shared = sorted(left_gates & right_gates)
                union = left_gates | right_gates
                edges.append({"source": left["id"], "target": right["id"], "shared_gates": shared,
                              "overlap": round(len(shared) / len(union), 6) if union else 0})
        return {"nodes": nodes, "edges": edges}
