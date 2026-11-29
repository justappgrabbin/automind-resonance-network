# AutoMind × Resonance Network — r1.5

Linux-native, local-first experiential resident network built on the actual AutoMind repository. The active application is a vanilla JavaScript frontend served by FastAPI; resident records, daily check-ins, pods, messages, ideas, immutable experiments, cultivation cycles, personal endeavors, knowledge documents, and coaching sessions persist additively in SQLite. Original Swift and React sources remain intact and are not represented as compiled or running.

## Run

```bash
cd app
python3 -m unittest discover -s tests -v
node --check src/main.js
python3 -m automind.resonance.api
```

Open `http://localhost:8000`. Dependencies are the existing AutoMind requirements plus FastAPI, Uvicorn, Pydantic, Swiss Ephemeris, python-multipart, and BeautifulSoup. PDF/DOCX ingestion additionally uses pypdf and python-docx when available. `RESONANCE_DB` selects the resident database; the Decision Cabinet store uses the same path with `.cabinet.db` appended.

`RESONANCE_MODEL_ROOT` selects the local Qwen weights directory. Model weights are not bundled in the source archive; **Ideas → Local models → Install now** downloads them on demand from the official Hugging Face link shown beside each model. Transformers and PyTorch are required for local generation. The complete deterministic English readers do not require model weights.

The original `docker-compose.yml` is retained for upstream source parity. It was not executed in r1.5 and the Compose context issue documented in earlier releases is not claimed fixed.

## Native resident workflows

### Network

Residents begin with local birth and profile records. The network provides access to the actual connected workspaces rather than treating source availability as integration. A new chart does **not** create behavioral predictions.

### Human Design

The BodyGraph contains nine centers, 64 gate positions, and all 36 channels. Activation rows retain separate personality/design, gate, line, color, tone, base, longitude, and sign columns. Derived structure includes type, authority, profile, incarnation-cross coordinates, defined centers/channels, and definition components.

Relationship comparison includes shared gates, electromagnetic channels, channels completed by the pair, and composite structure. Transit overlays use a stated timestamp and do not create event predictions.

Every calculated chart immediately includes a complete English structural reader covering type, authority, profile, definition, centers, channels, coordinate boundaries, and experimental interpretation limits. The optional local-Qwen button rewrites that verified structured result in narrative English; model failure falls back to the complete reader and never leaves a blank area.

This is an independent deterministic implementation using the existing Swiss Ephemeris tropical chart path. No requested Human Design repository snapshot was available, so repository-native interpretation is not claimed.

### Jyotish

Independent sidereal calculation uses Swiss Ephemeris with Lahiri ayanamsha. It exposes nine grahas, sidereal ascendant, whole-sign houses/life domains, nakshatras/padas, retrogression, navamsha, Vimshottari mahadashas, current period, and a cross-system calculation comparison. A complete English reader explains the calculated positions, current period, houses, navamsha, and non-predictive boundaries; optional local Qwen supplies narrative language only. Bazi remains a separate optional engine and is not a Jyotish substitute. No unavailable Nadi Template provenance is claimed.

### MyLife and resident endeavors

Profiles cover philosophy, aspirations, skills offered, help needed, availability, career, burnout, relationships, investment principles, quarter goals, and roadmap. Endeavors have their own status, next action, and progress records. All twelve MyLife Vault templates include an English usage guide while the complete original source text remains unchanged and accessible.

Dirty-form protection prevents an asynchronous refresh from erasing text while a resident is typing. Changing residents deliberately loads that resident’s own record.

### Decide

The actual bundled Decision Cabinet `deliberate`, `draft_decision_from_council`, `build_decision_map`, and `CabinetStore` functions run in the active application. The workspace exposes advisor selection, council records, native synthesis, options/costs/second-order effects, evolution paths, and outcome reviews. Decisions persist in the native Cabinet store.

Qwen is a language-only provider here: it can generate advisor language and synthesis but cannot replace Cabinet calculations or deterministic engines. Every deliberation includes complete English context for reading the council, options, consequences, scenarios, and later review. Without a ready model, the UI labels the run as native offline workflow and identifies model-dependent speeches/synthesis as ungenerated.

### Library

The independent local knowledge service ingests pasted text and UTF-8 TXT, Markdown, CSV, JSON, HTML, PDF, and DOCX content. It stores original-byte hashes, deterministic chunks, keywords, extractive summaries, and verbatim source quotes. Retrieval is lexical with exact-phrase boosts, not a generative answer engine or a claim of unavailable KnowledgeGPT integration. The clean r1.5 browser gate exercised Markdown ingestion; PDF/DOCX extraction is implemented but not separately verified there. Image-only/scanned PDF recognition is not claimed.

### Coach

All four complete Sage Coach workflows—career, crisis, spiritual, and startup—are optional. Each includes an English context guide and the unchanged complete source. Residents can add notes and save their own session records. No workflow is a universal governing rule, and no model-generated coaching dialogue is fabricated when no model ran.

### Ideas

- Real local Qwen weight download, deletion, status, loading, and generation through Transformers/PyTorch; no hosted inference key is required.
- Default `Qwen/Qwen2.5-0.5B-Instruct` for language, `Qwen/Qwen2.5-Coder-0.5B-Instruct` for code, and optional 1.5B variants; each has an official weights/license link and an on-demand install control.
- Real adaptive tree-search control, disabled until the configured coder model is ready.
- Resonance artifact verification through `ExperienceAgent.verify_solution`.
- Offline idea drafts are explicitly labeled as deterministic no-model fallback.
- Open prediction details remain sealed in every response until the session is complete.

### Daily and pods

All 15 daily tags persist locally; the same resident/date check-in updates instead of duplicating. Pods are created by residents, have membership/permissions, and store actual messages. Original hardcoded demo pod members, messages, forecasts, and shared metrics were not imported as observations.

### Practice and Experiments

Original prediction records remain immutable. Open predictions are sealed until the resident has independently completed the experiment. Responses may be supported, contradicted, or inconclusive **within that recorded session only**.

Supporting an expectation does not advance a person through conformity. Contradiction revises the system’s next expectation rather than reducing the resident. Layer and dose are not changed by either outcome. Two of three responses cannot establish a general behavioral relationship or developmental progress. Alternatives are neutral task/modality choices, not “value-aligned action” versus “approval seeking.”

The system learns from the individual; it does not train the individual to satisfy system expectations.

## Source and integration inventory

| Source | Exact version | Active role and boundary |
|---|---|---|
| AutoMind | `1a1ba234ee2bd1e831c6757cd2ec01c2e4ccf52e` | Original agent/search source preserved; Resonance verification connected; fresh adaptive search not rerun without coder weights |
| Sage Coach | `7b60a7d11360a910fe4647d2b661aa853639dfc3` | Four complete optional workflows plus resident sessions |
| Here Evidence Memory | `651b39f93cd248c2c603765239cb9bfd5c67aee8` | Exact evidence verification for ideas, daily notes, profiles, and cultivation provenance |
| Decision Cabinet | `c2b1451ac7a7fd2498fb50413fd35d92d752126b` | Native council, decision map, evolution paths, store, and reviews |
| Bazi Profile | `0681c16c92488a7da6b5cab9d6dcc5714658a94d` | Optional separate deterministic engine; no true-solar-time claim; not Jyotish |
| MyLife Vault | `39dad64cc42695a3de75ec93253527cd4cb0f2d1` | Full templates, personal profile/endeavor data, optional cultivation context |
| `Knowledge.zip` | SHA-256 `871e7eaadeed57cb181c3ae71ed27cdd2ff511454b8bde27762cfab7fa9d8701` | Original Swift/React preserved; local daily/pod/profile behavior connected; legacy apps not executed |

Pristine source copies are under `sources/`. See `INTEGRATION-AUDIT-r1.4.md` for all ten audit fields per source and `INTEGRATION-AUDIT-r1.5.md` for the additive English-reader/model changes. Unavailable Human Design, Jyotish Nadi Template, and KnowledgeGPT snapshots remain explicitly unintegrated; independent replacements carry no fabricated repository provenance.

## Qwen and AutoMind configuration

No setup is required for deterministic charts, English readers, knowledge, profiles, decisions, coaching, daily records, pods, or sealed experiments. For optional local narrative generation, open **Ideas → Local models**, use the official weights link to review the model and license, then select **Install now**. The application downloads only the required model files into `RESONANCE_MODEL_ROOT` (default `/tmp/automind-resonance-models`). A failed or unfinished download does not blank any reader.

The default language weights are published at <https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct>. The default coder weights are at <https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct>. Weights are deliberately excluded from source and verification archives. Explicit `OPENAI_*` variables remain AutoMind's optional remote-backend override; they are not needed for local Qwen.

The clean r1.5 browser gate started without installed weights and verified complete deterministic readers and offline Cabinet behavior. A separate live Chromium check then loaded the actual downloaded Qwen2.5 0.5B weights and generated an English Human Design narrative. That live check did not test coder weights or adaptive tree search.

## Additional API surfaces

- `GET /api/models` and `POST /api/models` for official-link status and on-demand install/enable/uninstall
- `POST /api/readings/{resident_id}` with `{"focus":"human-design"}` or `{"focus":"jyotish"}`
- `GET /api/charts/{resident_id}/human-design`
- `GET /api/charts/{resident_id}/human-design/bodygraph`
- `POST /api/charts/{resident_id}/human-design/relationship`
- `GET /api/charts/{resident_id}/human-design/transit?local_datetime=...`
- `GET /api/charts/{resident_id}/jyotish`
- `GET /api/charts/{resident_id}/comparison`
- `GET /api/decision-cabinet/catalog`
- `POST /api/decision-cabinet/deliberate`
- `GET /api/decision-cabinet/decisions`
- `POST /api/decision-cabinet/decisions/{decision_id}/review`
- `GET /api/knowledge/{resident_id}`
- `POST /api/knowledge/{resident_id}/text`
- `POST /api/knowledge/{resident_id}/upload`
- `POST /api/knowledge/{resident_id}/search`
- `GET /api/coach/workflows`
- `GET /api/coach/{resident_id}/sessions`
- `POST /api/coach/{resident_id}/sessions`
- `GET/PUT /api/mylife/{resident_id}/profile`
- `GET/POST /api/mylife/{resident_id}/endeavors`
- `PATCH /api/mylife/{resident_id}/endeavors/{endeavor_id}`

Earlier resident, model, idea, daily, pod, experiment, cultivation, evidence, Bazi, and source-consent endpoints remain. Existing databases are migrated additively; no upgrade deletes residents, logs, messages, evidence, or historical predictions.

## Verification

r1.5 executed 22 backend tests and a clean 28-check real Chromium pass. Browser coverage includes official on-demand model links, complete English Human Design and Jyotish readers, English MyLife/Coach guides, English decision context, all preserved desktop and phone workflows, all eleven phone destinations, 375/768/1024/1440 widths, ingestion/retrieval, real pods, sealed practice, and non-conformity cultivation. Console errors, page errors, failed same-origin requests, and page overflow were checked.

A separate live Chromium check loaded the actual downloaded `Qwen/Qwen2.5-0.5B-Instruct` weights and generated an English narrative from the deterministic Human Design result. See `AutoMind-Resonance-r1.5-Verification.md`, `AutoMind-Resonance-r1.5-verification/browser-results.json`, and `live-qwen-results.json`. Not verified: Docker, Swift/iOS, legacy React execution, fresh adaptive tree search, coder-weight generation, PDF/DOCX browser ingestion, scientific validation, external source refresh, and any old Lastapp service.

## Consent and privacy boundaries

Birth records, profiles, daily logs, pod messages, decision backgrounds, and coaching notes are sensitive. This remains a local prototype, not a production authenticated multi-user service.

External source refresh remains consent-gated, fixed-allowlist-only, and never silently overwrites bundled originals. Historical evidence and third-party content are untrusted data, not elevated instructions. No credentials belong in source or evidence archives.

The autonomous cultivation service may evaluate only stored real responses; it cannot fabricate human observations or mark its own practices complete. Original Lastapp endpoints and app identifiers are inert source text only and were never called.
