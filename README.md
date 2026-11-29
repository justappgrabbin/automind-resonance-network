# AutoMind Resonance Network r1.3

An additive extension of the actual [`zjunlp/AutoMind`](https://github.com/zjunlp/AutoMind) source at commit `1a1ba234ee2bd1e831c6757cd2ec01c2e4ccf52e`.

The original AutoMind agent, trajectory search, planning/coding strategies, interpreter, retrieval code, MLE-bench files, and run scripts remain in the release. The original README is preserved as `README-AutoMind-original.md`. Releases r1.0, r1.1, and r1.2 and the pristine upstream/source snapshots are not overwritten.

## Resident prediction loop

1. A resident signs up with name, birth date, local birth time, and birth place.
2. The extension resolves the place offline, determines its timezone, and uses Swiss Ephemeris to calculate personality and design coordinates, including planets, zodiac, houses, gates, lines, colors, tones, bases, and precise degree/minute/second values.
3. Four predictions are timestamped and stored before play. SQLite triggers prevent prediction updates and deletion.
4. The resident plays a choice-based experience. Events are persisted and completion compares the observed proportion with the prerecorded prediction.
5. Results are reported as supported, contradicted, or inconclusive.
6. The network view shows residents, shared-gate detail, and Jaccard gate overlap. Structural overlap is not scientific evidence of a relationship.

Optional Bazi calculation uses the bundled deterministic engine only after an explicit `male` or `female` engine input and a Zi-hour sect selection. Nothing is inferred from a name. True-solar-time correction is not applied.

## Daily check-ins and local pods

The **Daily** view additively integrates usable behavior from the user-supplied `Knowledge.zip` Resonance Network project:

- One check-in per resident and date, with resonance and mood scores from 0–4, an optional reflection, and up to 15 tags.
- Saving the same resident/date updates the existing record while preserving its ID and creation time. History reads back actual SQLite rows.
- Reflection notes enter the existing Here Evidence Memory exact-text verification pool. Relevant verified notes can appear in the next cultivation prediction's `evidence_source_ids`; saving a note never creates a human outcome.
- Pod creation automatically adds the creator as the first member. Joining is idempotent, only active members can post, and member/message counts come from SQLite queries.
- Pod conversations contain only messages stored by residents. The upload's hardcoded sample members, messages, forecasts, and shared metrics were not imported as real observations.

The pristine Swift/iOS and React projects are preserved under `sources/resonance-network-knowledge/Knowledge/`. `SOURCE.json` records the original archive SHA-256 (`871e7eaadeed57cb181c3ae71ed27cdd2ff511454b8bde27762cfab7fa9d8701`) and provenance. No license file was present in the user-supplied archive. The original Lastapp endpoints and app identifier remain source text only and are never called by this integration. The legacy questionnaire and forecast schemas are preserved but are not wired into prediction generation; the legacy iOS and React applications were not compiled or executed in this release.

## Autonomous self-cultivation

Open **Cultivation** to configure a per-resident, opt-in practice loop based on MyLife Vault's six-layer Life OS:

1. Body OS
2. Crisis OS
3. Time OS
4. Relationship OS
5. Decision OS
6. Identity OS

The resident supplies a starting layer and optional north star, quarter goal, current pattern, risk signal, and sounding board. Profile statements, prior ideas, and daily reflection notes pass through Here Evidence Memory's exact-text verification; Decision Cabinet and Sage Coach context and optional Bazi coordinate presence are recorded as provenance. MyLife's Saju calculator is not used as the primary basis for advice.

The deterministic policy makes no model-call claim. On the first enabled review it prerecords a prediction-first practice. It then waits for human observation:

- **supported:** advance at most one layer and increase dose by one, capped at layer 6/dose 3;
- **contradicted:** retain the layer and reduce dose by one, minimum 1;
- **inconclusive:** repeat the same layer and dose.

A background worker reviews opted-in residents every 60 seconds by default; completing an experience also triggers a synchronous review. Set `RESONANCE_CULTIVATION_INTERVAL` to change the interval. Only one unobserved cultivation prediction can be open per resident. The worker may create the next practice, but it cannot complete practices, invent observations, modify immutable predictions, enable source access, or rewrite source code. Disabling consent preserves all existing records and stops new practice creation.

## Local Qwen and idea intake

Open **Ideas → Local models** to install, uninstall, enable, or disable task-specific models. One model can be active per task:

- Ideas: `Qwen/Qwen2.5-0.5B-Instruct` by default.
- AutoMind coder: `Qwen/Qwen2.5-Coder-0.5B-Instruct` by default.
- Optional 1.5B idea/coder entries are available but are not required.

Inference runs locally on CPU. Installing weights requires an external Hugging Face download; after installation, inference is local-only. The download-only mirror fallback is `https://hf-mirror.com`. No OpenAI key is required. Model status and download errors are shown rather than hidden.

An unfinished idea produces one schema-validated, prediction-first experience. The tiny model's mechanical schema defects can be repaired by the validator; every repair is recorded in `prediction.basis.validation_notes`. If no model is ready, the original deterministic draft remains available and is explicitly labeled **no model call claimed**.

**Run adaptive tree search** retains the original AutoMind drafting, improvement, debugging, execution, mixed coding, and trajectory behavior. `ExperienceAgent` overrides only Resonance artifact verification, while the original planner/coder/improver query functions are routed to the local coder provider. The tiny 0.5B coder is experimental: the recorded r1.1 verification run made real model calls but produced zero valid solutions. Do not interpret a ready model as a guarantee of a usable search result.

### Optional original remote backend

OpenAI-compatible AutoMind remains an explicit override, not a requirement:

```bash
export OPENAI_API_KEY="your-key"
export OPENAI_BASE_URL="your-compatible-endpoint"
export AUTOMIND_RESONANCE_MODEL="gpt-4.1-mini"
```

A ready local model takes precedence. Without a ready local model or explicitly configured remote backend, no live-model run is claimed.

## Bundled sources and consent

Exact source snapshots and their notices are shipped under `sources/`:

- `sage-coach` — `7b60a7d11360a910fe4647d2b661aa853639dfc3`
- `here-evidence-memory` — `651b39f93cd248c2c603765239cb9bfd5c67aee8`
- `decision-cabinet` — `c2b1451ac7a7fd2498fb50413fd35d92d752126b`
- `bazi-profile` — `0681c16c92488a7da6b5cab9d6dcc5714658a94d`
- `mylife-vault` — `39dad64cc42695a3de75ec93253527cd4cb0f2d1` (`https://github.com/yys5584/mylife-vault.git`)

The idea path uses exact-quote verification for prior resident ideas, local Decision Cabinet knowledge retrieval, and keyword-selected Sage Coach skill context. Cultivation additionally reads MyLife's `templates/life_os.md` and `templates/roadmap.md`, records their SHA-256 hashes, and selects the relevant six-layer section. Provenance is stored with the prediction. Third-party content is untrusted data, not elevated instruction. MyLife's MIT code license and separate template-framework notice are preserved in its bundled `LICENSE`.

Open **Ideas → Bundled sources & permissions** to read the in-container license/security documents. External access is deny-by-default and consent is stored per source. Refresh fetches only the fixed codeload archive for the registered commit, with a 50 MB limit. Refreshes are stored under `/data/source-refreshes`; bundled originals are never modified.

## Self-host in a Linux container

Requirements: Docker with Compose.

```bash
docker compose up --build
```

Open `http://localhost:8000`. Set `RESONANCE_PORT` to change the host port.

The image contains Python, Node 20, the built Evidence Memory package, and Bazi engine dependencies. It runs as a non-root user with a read-only root filesystem. The named `resonance-data` volume persists:

- SQLite at `/data/resonance.db`
- model weights/settings at `/data/models`
- source permissions/refreshes at `/data`
- AutoMind search outputs at `/data/searches`
- Hugging Face cache at `/data/huggingface`

The container build itself was not executed in the r1.1, r1.2, or r1.3 verification environments because Docker was unavailable; see the Verification note. Equivalent source/API/runtime checks were run directly on Linux.

## Run without Docker

```bash
bash start-resonance.sh
```

Open `http://localhost:8000`. For persistent non-container data, set `RESONANCE_DB`, `RESONANCE_DATA_ROOT`, `RESONANCE_MODEL_ROOT`, and `RESONANCE_SEARCH_ROOT` to writable paths. Node 20 and the Bazi engine dependencies must be installed in `sources/bazi-profile/engine/bazi-engineering`; Evidence Memory's built `dist/` is included.

## Test

```bash
python3 -m unittest tests.test_resonance tests.test_cultivation tests.test_knowledge -v
node --check src/main.js
```

The r1.1 Verification note records source/API integration, real local generation, consent-gated refresh, adaptive-search results, desktop/mobile browser click-through, and unverified items. The r1.2 note adds the repeatable cultivation integration tests, API worker lifecycle, outcome-triggered automation, MyLife terms, and the 21-check desktop/mobile browser pass. The r1.3 note adds eight passing backend tests, daily-note evidence provenance, pod permission checks, and a 31-check desktop/mobile browser pass with zero console/page/request errors.

## Scope

This is a local research prototype, not an authenticated production multi-user service. Birth records, self-cultivation profile text, daily reflections, and pod messages are sensitive. Supported/contradicted/inconclusive labels describe only the recorded game observations against the prerecorded rule; they do not establish scientific truth or validate astrology, Human Design, Bazi, self-cultivation efficacy, or a relationship claim.

## Restore a GitHub clone

The private GitHub repository keeps the additive integration code and a text-encoded copy of the complete original `Knowledge.zip`; large upstream/source snapshots are restored by the pinned bootstrap rather than duplicated in Git history.

```bash
bash bootstrap.sh
bash start-resonance.sh
```

`bootstrap.sh` retrieves AutoMind and the five third-party source snapshots at their exact recorded commits. `scripts/restore_knowledge.py` then reassembles the ordered text parts under `Knowledge.zip.base64.parts/`, decodes the bundled payload, requires the original archive SHA-256 `871e7eaadeed57cb181c3ae71ed27cdd2ff511454b8bde27762cfab7fa9d8701`, checks every ZIP member CRC and path, and restores the complete Swift/iOS and React tree—including the original binary `react_build.zip`. Splitting the checked-in text does not change the decoded archive. Existing restored originals are left untouched. The checked-in `SOURCE.json` records the upload's provenance and integration limits.
