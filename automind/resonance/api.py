"""FastAPI entry point for AutoMind + Resonance Network r1.3."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .chart import calculate_chart
from .cultivation import CultivationService
from .engine import generate_from_idea, initial_designs, live_model_configured
from .local_models import models
from .model_gateway import provider
from .integrations import calculate_bazi, cabinet_context, retrieve_verified_evidence, sage_context
from .source_access import access
from .store import Store

ROOT = Path(__file__).resolve().parents[2]
SOURCE_COMMIT = "1a1ba234ee2bd1e831c6757cd2ec01c2e4ccf52e"
store = Store(os.environ.get("RESONANCE_DB", "/tmp/automind-resonance.db"))
cultivation = CultivationService(store)


@asynccontextmanager
async def lifespan(_: FastAPI):
    cultivation.start()
    yield
    cultivation.stop()


app = FastAPI(title="AutoMind Resonance Network", version="1.3", lifespan=lifespan)


class ResidentInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    birth_date: str
    birth_time: str
    place: str = Field(min_length=2, max_length=200)
    bazi_gender: str = "unspecified"
    bazi_sect: int = Field(default=2, ge=1, le=2)


class IdeaInput(BaseModel):
    resident_id: str
    text: str = Field(min_length=3, max_length=12000)


class SessionInput(BaseModel):
    resident_id: str
    experience_id: str


class EventInput(BaseModel):
    sequence: int = Field(ge=0)
    event_type: str = Field(min_length=1, max_length=100)
    payload: dict
    client_time: str | None = None


class SearchInput(BaseModel):
    resident_id: str
    idea: str = Field(min_length=3, max_length=12000)
    steps: int = Field(default=3, ge=1, le=8)


class ModelInput(BaseModel):
    id: str
    install: bool = False
    uninstall: bool = False
    on: bool | None = None


class SourcePermissionInput(BaseModel):
    external_allowed: bool


class BaziInput(BaseModel):
    gender: str
    sect: int = Field(default=2, ge=1, le=2)


class CultivationInput(BaseModel):
    enabled: bool = False
    initial_layer: int = Field(default=2, ge=1, le=6)
    north_star: str = Field(default="", max_length=1000)
    quarter_goal: str = Field(default="", max_length=1000)
    current_pattern: str = Field(default="", max_length=2000)
    risk_signal: str = Field(default="", max_length=1000)
    sounding_board: str = Field(default="", max_length=200)


class DailyLogInput(BaseModel):
    log_date: str
    resonance_score: int = Field(ge=0, le=4)
    mood_score: int = Field(ge=0, le=4)
    note: str = Field(default="", max_length=5000)
    selected_tags: list[str] = Field(default_factory=list, max_length=15)


class PodInput(BaseModel):
    resident_id: str
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=2000)
    resonance_theme: str = Field(min_length=1, max_length=200)
    guidance: str = Field(default="", max_length=2000)


class PodMemberInput(BaseModel):
    resident_id: str


class PodMessageInput(BaseModel):
    resident_id: str
    message: str = Field(min_length=1, max_length=4000)


def call(action):
    try:
        return action()
    except KeyError as error:
        raise HTTPException(404, str(error)) from error
    except PermissionError as error:
        raise HTTPException(403, str(error)) from error
    except (ValueError, RuntimeError) as error:
        raise HTTPException(400, str(error)) from error


@app.get("/api/status")
def status():
    return {
        "product": "AutoMind Resonance Network", "version": "r1.3",
        "upstream": "https://github.com/zjunlp/AutoMind.git", "source_commit": SOURCE_COMMIT,
        "automind_model_configured": live_model_configured("ideas"),
        "ideas_model_ready": live_model_configured("ideas"), "coder_model_ready": live_model_configured("coder"),
        "ideas_provider": provider("ideas"), "coder_provider": provider("coder"),
        "original_mle_path": "preserved", "residents": len(store.list_residents()),
    }


@app.get("/api/models")
def model_status():
    return {"models": models.status(), "root": str(models.root)}


@app.post("/api/models")
def configure_model(input: ModelInput):
    def action():
        if input.uninstall:
            models.uninstall(input.id)
        elif input.install:
            models.ensure(input.id)
        if input.on is not None:
            models.switch(input.id, input.on)
        return {"models": models.status()}
    return call(action)


@app.get("/api/sources")
def sources():
    return {"sources": access.catalog(), "external_default": "deny"}


@app.get("/api/sources/{source_id}/terms")
def source_terms(source_id: str):
    return call(lambda: access.terms(source_id))


@app.post("/api/sources/{source_id}/permission")
def source_permission(source_id: str, input: SourcePermissionInput):
    return call(lambda: access.set_permission(source_id, input.external_allowed))


@app.post("/api/sources/{source_id}/refresh")
def refresh_source(source_id: str):
    return call(lambda: access.refresh(source_id))


@app.post("/api/residents", status_code=201)
def create_resident(input: ResidentInput):
    def action():
        chart = calculate_chart(input.birth_date, input.birth_time, input.place)
        if input.bazi_gender != "unspecified":
            chart["bazi"] = calculate_bazi(input.birth_date, input.birth_time, input.bazi_gender, input.bazi_sect)
        resident = store.create_resident(input.name, input.birth_date, input.birth_time, input.place, chart)
        designs = [store.add_design(resident["id"], None, design) for design in initial_designs(resident)]
        return {"resident": resident, "initial_designs": designs}
    return call(action)


@app.get("/api/residents")
def residents():
    return {"residents": store.list_residents()}


@app.post("/api/residents/{resident_id}/bazi")
def resident_bazi(resident_id: str, input: BaziInput):
    def action():
        resident = store.get_resident(resident_id)
        return calculate_bazi(resident["birth_date"], resident["birth_time"], input.gender, input.sect)
    return call(action)


@app.get("/api/network")
def network():
    return store.network()


@app.get("/api/predictions")
def predictions(resident_id: str | None = None):
    return {"predictions": store.list_predictions(resident_id)}


@app.post("/api/ideas", status_code=201)
def ideas(input: IdeaInput):
    def action():
        resident = store.get_resident(input.resident_id)
        evidence_result = retrieve_verified_evidence(store.list_ideas(input.resident_id), input.resident_id, input.text)
        source_context = {"evidence": evidence_result["evidence"], "evidence_verified": evidence_result["verified"],
                          "cabinet": cabinet_context(input.text), "sage": sage_context(input.text)}
        designs, engine = generate_from_idea(input.text, resident, source_context)
        idea = store.create_idea(input.resident_id, input.text, engine)
        saved = [store.add_design(input.resident_id, idea["id"], design) for design in designs]
        return {"idea": idea, "designs": saved}
    return call(action)


@app.get("/api/cultivation/{resident_id}")
def cultivation_state(resident_id: str):
    return call(lambda: cultivation.state(resident_id))


@app.put("/api/cultivation/{resident_id}")
def save_cultivation(resident_id: str, input: CultivationInput):
    return call(lambda: cultivation.save_profile(resident_id, input.model_dump()))


@app.post("/api/cultivation/{resident_id}/cycle")
def cultivation_cycle(resident_id: str):
    return call(lambda: cultivation.run_cycle(resident_id, "manual-review"))


@app.get("/api/logs/{resident_id}")
def daily_logs(resident_id: str):
    return call(lambda: {
        "logs": store.list_daily_logs(resident_id),
        "source": "resonance-network-knowledge",
        "tags": ["clarity", "friction", "creativity", "connection", "renewal", "transformation", "balance", "insight", "flow", "resistance", "breakthrough", "harmony", "challenge", "growth", "peace"],
    })


@app.put("/api/logs/{resident_id}")
def save_daily_log(resident_id: str, input: DailyLogInput):
    def action():
        log = store.save_daily_log(resident_id, input.model_dump())
        cultivation.run_cycle(resident_id, "daily-check-in")
        return {"log": log, "logs": store.list_daily_logs(resident_id)}
    return call(action)


@app.get("/api/pods")
def pods():
    return {"pods": store.list_pods(), "source": "resonance-network-knowledge", "storage": "local SQLite; no external app service called"}


@app.post("/api/pods", status_code=201)
def create_pod(input: PodInput):
    value = input.model_dump()
    resident_id = value.pop("resident_id")
    return call(lambda: store.create_pod(resident_id, value))


@app.post("/api/pods/{pod_id}/members")
def join_pod(pod_id: str, input: PodMemberInput):
    return call(lambda: store.join_pod(pod_id, input.resident_id))


@app.get("/api/pods/{pod_id}/messages")
def pod_messages(pod_id: str):
    return call(lambda: {"messages": store.list_pod_messages(pod_id)})


@app.post("/api/pods/{pod_id}/messages", status_code=201)
def create_pod_message(pod_id: str, input: PodMessageInput):
    return call(lambda: store.create_pod_message(pod_id, input.resident_id, input.message))


@app.post("/api/sessions", status_code=201)
def start_session(input: SessionInput):
    return call(lambda: store.start_session(input.experience_id, input.resident_id))


@app.post("/api/sessions/{session_id}/events", status_code=201)
def record_event(session_id: str, input: EventInput):
    return call(lambda: store.add_event(session_id, input.sequence, input.event_type, input.payload, input.client_time))


@app.post("/api/sessions/{session_id}/complete")
def complete_session(session_id: str):
    def action():
        outcome = store.complete_session(session_id)
        prediction = next(p for p in store.list_predictions() if p["id"] == outcome["prediction_id"])
        cultivation.review_outcome(prediction["resident_id"])
        return outcome
    return call(action)


@app.post("/api/automind/search")
def automind_search(input: SearchInput):
    if not live_model_configured("coder"):
        models.ensure("coder")
        raise HTTPException(409, "Install and enable the local Qwen coder model to run AutoMind adaptive search. No model run is claimed without it; OpenAI remains an explicit optional override.")
    def action():
        from .search import ResonanceSearch
        resident = store.get_resident(input.resident_id)
        model = models.active_model("coder")["repo"] if models.ready("coder") else os.environ.get("AUTOMIND_RESONANCE_MODEL", "gpt-4.1-mini")
        search_root = Path(os.environ.get("RESONANCE_SEARCH_ROOT", str(ROOT / "data" / "searches")))
        search = ResonanceSearch(input.idea, resident, search_root / f"{input.resident_id[:8]}-{os.urandom(3).hex()}", model)
        result = search.run(input.steps)
        result["provider"] = provider("coder")
        return result
    return call(action)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "index.html")


app.mount("/src", StaticFiles(directory=ROOT / "src"), name="src")
app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")
