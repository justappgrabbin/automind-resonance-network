# AutoMind Resonance Network r1.2

Prediction-first social experiences built additively on the actual [`zjunlp/AutoMind`](https://github.com/zjunlp/AutoMind), with local-first tiny Qwen models and bounded autonomous self-cultivation using MyLife Vault.

## Complete source bootstrap

This repository contains the readable r1.2 integration source. Run the bootstrap once to retrieve the unchanged upstream AutoMind tree and all five third-party source snapshots at their verified commits:

```bash
bash bootstrap.sh
bash start-resonance.sh
```

Open `http://localhost:8000`. The bootstrap requires Git, Node.js, npm, Python, and network access. It preserves the integration files, builds Evidence Memory, and installs the Bazi engine's Node dependencies. After bootstrapping, self-hosting with Docker is also available:

```bash
docker compose up --build
```

No runtime database, model weights, birth records, cultivation profiles, source permissions, or search outputs are included in this repository.

## Resident prediction loop

Birth data is calculated into a local coordinate record. Predictions are timestamped and made immutable before play. Choice events produce supported, contradicted, or inconclusive outcomes against the prerecorded rule. Results do not establish scientific truth or validate astrology, Human Design, Bazi, MyLife, or a relationship claim.

## Autonomous MyLife cultivation

Open **Cultivation** to opt in per resident and provide a north star, quarter goal, current pattern, risk signal, and optional sounding board. The deterministic policy uses exact-verified profile/prior evidence and MyLife's six-layer Life OS to prerecord a practice, then waits for human observation:

- **Supported:** advance at most one layer and increase dose by one, capped at layer 6/dose 3.
- **Contradicted:** retain the layer and reduce dose by one, minimum 1.
- **Inconclusive:** repeat layer and dose.

A background worker and synchronous outcome review select the next practice. Only one unobserved cultivation prediction can be open per resident. The system cannot complete its own practices, invent observations, alter immutable predictions, enable external source access, or rewrite its source code. Set `RESONANCE_CULTIVATION_INTERVAL` to change the default 60-second review interval.

## Local Qwen and sources

The default idea and coder models are Qwen2.5 0.5B Instruct variants, with optional 1.5B entries. Weights require an initial Hugging Face download; inference then runs locally on CPU. No OpenAI key is required, and a configured OpenAI-compatible backend remains an explicit fallback. Deterministic drafts are labeled honestly when no model is ready.

The bootstrap pins:

- AutoMind: `1a1ba234ee2bd1e831c6757cd2ec01c2e4ccf52e`
- Sage Coach: `7b60a7d11360a910fe4647d2b661aa853639dfc3`
- Here Evidence Memory: `651b39f93cd248c2c603765239cb9bfd5c67aee8`
- Decision Cabinet: `c2b1451ac7a7fd2498fb50413fd35d92d752126b`
- Bazi Profile: `0681c16c92488a7da6b5cab9d6dcc5714658a94d`
- MyLife Vault: `39dad64cc42695a3de75ec93253527cd4cb0f2d1`

Third-party licenses and notices remain in their source snapshots. In-container external refresh is deny-by-default and consent-gated per source.

## Tests

After bootstrapping and installing `resonance-requirements.txt`:

```bash
python3 -m unittest tests.test_resonance tests.test_cultivation -v
node --check src/main.js
```

The verified r1.2 release passed 6 integration tests and 21 desktop/mobile Chromium checks with zero console, page, or failed-request errors. The browser run verified supported → Layer 3/dose 3 and contradicted → Layer 3/dose 2, duplicate prevention, opt-out preservation, MyLife terms, and 375px layouts.

## Limits

This is a local research prototype, not an authenticated production multi-user service. Docker build/execution and a long-running worker soak test were not verified in the release environment. No new r1.2 Qwen generation or AutoMind adaptive-search benchmark was run; the earlier real 0.5B coder search produced zero valid solutions. Birth records and cultivation profile text are sensitive.
