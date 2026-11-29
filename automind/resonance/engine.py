"""Idea-to-experiment engine wired to AutoMind's actual model backend."""
from __future__ import annotations

import hashlib
import json
import os
from typing import Any

from .chart import GATE_ORDER
from .local_models import models
from .model_gateway import openai_configured, provider, query, ready

GATE_NAMES = {
    1:"Creative expression",2:"Direction",3:"Ordering change",4:"Formulation",5:"Patterns",6:"Boundaries",7:"Guidance",8:"Contribution",
    9:"Focus",10:"Individual behavior",11:"Ideas",12:"Expression",13:"Listening",14:"Resources",15:"Extremes",16:"Experimentation",
    17:"Opinions",18:"Correction",19:"Approach",20:"Present action",21:"Control",22:"Openness",23:"Insight",24:"Reflection",
    25:"Acceptance",26:"Influence",27:"Care",28:"Purposeful risk",29:"Commitment",30:"Desire",31:"Leadership",32:"Continuity",
    33:"Retreat",34:"Power",35:"Experience",36:"Crisis response",37:"Cooperation",38:"Opposition",39:"Provocation",40:"Solitude",
    41:"Imagination",42:"Completion",43:"Breakthrough",44:"Pattern recognition",45:"Distribution",46:"Embodiment",47:"Realization",48:"Depth",
    49:"Rejection",50:"Values",51:"Initiative",52:"Stillness",53:"Beginnings",54:"Aspiration",55:"Mood",56:"Stimulation",
    57:"Intuitive response",58:"Improvement",59:"Connection",60:"Limitation",61:"Inner truth",62:"Details",63:"Doubt",64:"Possibility",
}


def live_model_configured(task: str = "ideas") -> bool:
    """True when a local Qwen or an explicitly configured remote model can run."""
    return ready(task)


def _basis(resident: dict, layer: str, planet: str, source: str) -> dict:
    return {"source": source, "layer": layer, "planet": planet, "coordinate": resident["chart"][layer][planet]}


def _design(statement: str, target: str, alternative: str, title: str, basis: dict, rounds: int = 5) -> dict:
    return {
        "prediction": {
            "statement": statement, "target_option": target, "operator": ">=", "expected_value": 0.6, "basis": basis,
        },
        "experience": {
            "title": title, "kind": "choice-field",
            "config": {
                "rounds": rounds,
                "instructions": "Choose the option that most closely matches what you would do. There is no preferred answer.",
                "options": [target, alternative],
                "prompts": [
                    f"Round {index + 1}: a new situation presents the same underlying choice." for index in range(rounds)
                ],
            },
        },
    }


def initial_designs(resident: dict) -> list[dict]:
    anchors = [
        ("personality", "Sun", "choose a self-directed route", "follow a suggested route", "Direction of travel"),
        ("personality", "Earth", "preserve the initial approach", "change approach as conditions shift", "Stability under change"),
        ("design", "Sun", "act before consulting others", "consult others before acting", "Initiative and consultation"),
        ("design", "Earth", "work in a visible social field", "work in an undisturbed private field", "Social field preference"),
    ]
    designs = []
    for layer, planet, first, second, title in anchors:
        coordinate = resident["chart"][layer][planet]
        signature = sum(int(coordinate[key]) for key in ("gate", "line", "color", "tone", "base"))
        target, alternative = (first, second) if signature % 2 else (second, first)
        gate_name = GATE_NAMES[coordinate["gate"]]
        statement = f"In five {gate_name.lower()} scenarios, {resident['name']} will select '{target}' on at least 60% of rounds."
        designs.append(_design(statement, target, alternative, title, _basis(resident, layer, planet, "initial-coordinate-hypothesis")))
    return designs


def _validate_live_design(item: dict, resident: dict, idea: str, engine_name: str, repair: bool = False) -> dict:
    prediction = item["prediction"]
    experience = item["experience"]
    config = experience["config"]
    raw_options = config.get("options", [])
    if not isinstance(raw_options, list):
        raw_options = []
    options = list(dict.fromkeys(str(option).strip() for option in raw_options if str(option).strip()))
    notes = []
    if len(options) != 2:
        if not repair:
            raise ValueError("Each experience needs two distinct options")
        if not options:
            target = str(prediction.get("target_option", "")).strip() or "Follow the initial approach"
            options = [target]
        if len(options) == 1:
            options.append("Choose a different approach")
        options = options[:2]
        notes.append("validator repaired the model output to two distinct playable options")
    config["options"] = options
    if prediction.get("target_option") not in options:
        if not repair:
            raise ValueError("Prediction target must be one of the experience options")
        prediction["target_option"] = options[0]
        notes.append("target aligned to first model-generated option")
    config["rounds"] = max(3, min(12, int(config.get("rounds", 5))))
    config["prompts"] = list(config.get("prompts", []))[: config["rounds"]]
    while len(config["prompts"]) < config["rounds"]:
        config["prompts"].append(f"Round {len(config['prompts']) + 1}: apply the choice to a new situation.")
        notes.append("missing round prompt supplied by validator")
    prediction["expected_value"] = max(0.0, min(1.0, float(prediction.get("expected_value", 0.6))))
    prediction["operator"] = prediction.get("operator", ">=")
    if prediction["operator"] not in (">=", "<=", "=="):
        prediction["operator"] = ">="
    statement = str(prediction.get("statement", "")).strip()
    if repair and (not statement or statement.endswith("?")):
        prediction["statement"] = f"{resident['name']} will select '{prediction['target_option']}' on at least 60% of rounds in {experience.get('title', 'this experience')}."
        notes.append("question rewritten as a prerecorded prediction by validator")
    if repair and str(config.get("instructions", "")).lower() in ("neutral instructions", ""):
        config["instructions"] = "Choose the option that most closely matches what you would do. There is no preferred answer."
        notes.append("neutral instructions supplied by validator")
    prediction["basis"] = {"source": "automind-idea-engine", "idea": idea, "resident_id": resident["id"], "model": engine_name,
                           "validation_notes": notes}
    experience["kind"] = "choice-field"
    return {"prediction": prediction, "experience": experience}


def _model_resident(resident: dict) -> dict:
    """Compact hypothesis input; the complete chart remains untouched in storage."""
    fields = ("gate", "line", "color", "tone", "base", "zodiac", "house")
    return {
        "name": resident["name"],
        "coordinates": {
            layer: {planet: {key: coordinate[key] for key in fields if key in coordinate}
                    for planet, coordinate in resident["chart"][layer].items()}
            for layer in ("personality", "design")
        },
    }


def _local_qwen_design(raw_idea: str, resident: dict, engine_name: str, source_context: dict | None = None) -> dict:
    anchors = {f"{layer} {planet}": resident["chart"][layer][planet]
               for layer in ("personality", "design") for planet in ("Sun", "Earth")}
    coordinates = {name: {key: coordinate[key] for key in ("gate", "line", "color", "tone", "base")}
                   for name, coordinate in anchors.items()}
    system = """Return only one valid JSON object in exactly this shape:
{"prediction":{"statement":"one testable sentence","target_option":"first choice","operator":">=","expected_value":0.6},"experience":{"title":"short title","kind":"choice-field","config":{"rounds":3,"instructions":"Choose freely; there is no preferred answer.","options":["first choice","second choice"],"prompts":["concrete situation 1","concrete situation 2","concrete situation 3"]}}}
Replace every example value with content specific to the idea. Use three distinct concrete prompts. The target_option must exactly equal one options value. Do not add markdown."""
    user = {"unfinished_idea": raw_idea, "resident_name": resident["name"], "hypothesis_coordinates": coordinates,
            "instruction": "Create one three-round experience. State a prediction, not a question."}
    if source_context:
        user["verified_prior_idea_quotes"] = source_context.get("evidence", [])
        user["decision_cabinet_knowledge"] = source_context.get("cabinet", {}).get("digest")
        user["sage_coach_method"] = source_context.get("sage")
    response = query(task="ideas", system_message=system, user_message=user,
                     model=models.active_model("ideas")["repo"], temperature=0, max_tokens=500)
    parsed = json.loads(response.strip().removeprefix("```json").removesuffix("```").strip())
    if isinstance(parsed, list):
        parsed = parsed[0]
    design = _validate_live_design(parsed, resident, raw_idea, engine_name, repair=True)
    if source_context:
        design["prediction"]["basis"]["bundled_sources"] = {
            "evidence_verified": source_context.get("evidence_verified", False),
            "evidence_source_ids": [item["sourceId"] for item in source_context.get("evidence", [])],
            "decision_cabinet_knowledge_ids": source_context.get("cabinet", {}).get("knowledge_ids", []),
            "sage_coach_skill": (source_context.get("sage") or {}).get("skill"),
        }
    return design


def generate_from_idea(raw_idea: str, resident: dict, source_context: dict | None = None) -> tuple[list[dict], str]:
    """Use local Qwen first, optional remote AutoMind second, otherwise an explicit draft."""
    if models.ready("ideas"):
        engine_name = provider("ideas") + " · schema-validated"
        return [_local_qwen_design(raw_idea, resident, engine_name, source_context)], engine_name
    if live_model_configured("ideas"):
        from ..utils.response import extract_json

        engine_name = provider("ideas")
        model = os.environ.get("AUTOMIND_RESONANCE_MODEL", "gpt-4.1-mini")
        system = {
            "Role": "You are AutoMind designing falsifiable, playable social experiences from an unfinished research idea.",
            "Requirements": [
                "Return JSON only with a top-level designs array containing three designs.",
                "Each design has prediction and experience objects.",
                "prediction: statement, target_option, operator (>=, <=, ==), expected_value (0..1).",
                "experience: title, kind='choice-field', config with rounds, instructions, exactly two options, and one concrete prompt per round.",
                "Predict before observation. The target option must exactly match one option. Do not state that birth coordinates establish facts about a person.",
                "Use the resident coordinates as hypothesis-generating input and retain the user's idea without replacing it with a generic personality test.",
            ],
            "Resident": _model_resident(resident),
        }
        response = query(task="ideas", system_message=system, user_message={"Unfinished idea": raw_idea, "Bundled source context": source_context},
                         model=model, temperature=0.4, max_tokens=1000)
        parsed = extract_json(response)
        candidates = parsed if isinstance(parsed, list) else parsed["designs"]
        designs = [_validate_live_design(item, resident, raw_idea, engine_name) for item in candidates[:3]]
        if not designs:
            raise ValueError("The model returned no usable designs")
        return designs, engine_name

    if models.wanted("ideas"):
        models.ensure("ideas")
        download = models.job("ideas")
        note = "download started" if download["state"] == "downloading" else download.get("error") or "not installed"
    else:
        note = "model switched off"
    coordinate = resident["chart"]["personality"]["Sun"]
    alternatives = ("explore an unfamiliar option", "use a familiar option")
    digest = hashlib.sha256(raw_idea.encode()).digest()[0]
    target, alternative = alternatives if digest % 2 else alternatives[::-1]
    statement = f"During an experience derived from the idea '{raw_idea}', {resident['name']} will select '{target}' in at least 60% of rounds."
    design = _design(statement, target, alternative, "Idea exploration", _basis(resident, "personality", "Sun", "local-deterministic-draft"))
    design["prediction"]["basis"]["idea"] = raw_idea
    return [design], f"Local deterministic draft · no model call claimed · Qwen {note}"
