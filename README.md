# Chart Evidence

[Review desk](https://harsh23kashyap.github.io/chart-evidence/) · [Findings](FINDINGS.md)

A controlled local vision-model study and an interactive review desk inspired by [When Visuals Aren’t the Problem](https://arxiv.org/abs/2603.22368v2).

**Completed local study; publication verification is recorded separately.** Both amended collections are terminal and independently checked. Evidence-first got 24/48 judgments right on both criteria, compared with 19/48 for the direct prompt and 23/48 for explicit rules. All three missed every truncated-axis issue. The unchanged repeat matched all 144 response texts, including 12 invalid outputs. These are authored-fixture findings, not a general model-quality claim. The original checkpoint returned 144 invalid or truncated final answers. Its preserved failure is documented in [ORIGINAL_ATTEMPT.md](ORIGINAL_ATTEMPT.md). A separate prospective instruction-checkpoint amendment is frozen at ea0c263; it retains the original cases, prompts and output budget. It is not a replacement primary run.

The authored suite has 48 chart/caption pairs, 12 value families and 24 unique PNGs. Three fixed prompts share the same image and schema: direct, numerical evidence first, and explicit rules. The last supplies the generator’s criteria and is a strong control. None of this reproduces the paper’s 3015-pair, 14-label benchmark or establishes general misinformation-detection quality.

## Run and verify

Python 3.12+ and Node are sufficient for checking saved evidence. Pillow 12.0.0 is pinned for image checks.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python check.py results/first
cd amended-instruct
../.venv/bin/python check.py
```

New inference additionally requires the separately acquired pinned instruction checkpoint and isolated Ollama runtime described in MODEL.json, RUNTIME.json and PROTOCOL.md inside amended-instruct. The original server is not replaced. The collector requires the official runtime executable at `qa/isolated-ollama/ollama` relative to the repository root, with the exact binary SHA in RUNTIME.json. Acquire/extract the official archive from its recorded source and verify its recorded archive SHA before execution. Keep model weights private and outside the release. Start its server on 127.0.0.1:11435 with a separate model store, then pull the exact tag and confirm the digest. The collector refuses model/runtime drift. It never silently switches checkpoints.

After those prerequisites:

```sh
../.venv/bin/python collect.py results/first
../.venv/bin/python analyze.py results/first
../.venv/bin/python check.py results/first
# Preserve the completed first collection before one unchanged repeat.
../.venv/bin/python collect.py results/fresh
../.venv/bin/python analyze.py results/fresh
../.venv/bin/python check.py results/fresh
../.venv/bin/python compare_collections.py
cd ..
.venv/bin/python build_projection.py
# verify_release.py additionally needs the release manifest generated for publication.
.venv/bin/python verify_release.py
python3 -m http.server 4621 --bind 127.0.0.1 --directory website
```

Collectors append full raw HTTP response bodies, request/image hashes and timings immediately. No classification retry; one retry for specified transport failures. Partial collections cannot become a completed projection. Malformed/truncated outputs stay in the denominator. The independent checker imports neither the collector nor analyzer.

## Boundaries

Charts, captions and application code are newly authored. No original social posts or benchmark images are redistributed. Original author code was read privately, not copied into this project. Model weights are Apache 2.0 and not bundled. Application interactions replay saved outputs; they do not run live inference or judge arbitrary uploaded charts. Notes and exported receipts are review artifacts, not new scientific labels. No outreach has been sent.
