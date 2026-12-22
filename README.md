# SmartHire AI
### Adaptive Technical Interview Practice · Rubric Evaluation · Local LLM

A learning-oriented interview application extending the original fixed-question CLI into a local browser app and REST API. It is designed for technical practice, not automated hiring decisions.

## Features
- 32 curated technical questions across eight topics and three difficulty levels.
- Resume-based topic suggestions from a text PDF or TXT (local keyword extraction, not an LLM-generated candidate profile).
- Adaptive question selection using prior practice scores, without repeating questions.
- Transparent rubric points, missing concepts, reference answers and optional JSON-structured Ollama evaluation with quoted evidence validation.
- SQLite interview history and downloadable JSON report; local session deletion.
- Offline keyword-coverage fallback clearly labeled, no paid APIs.

## Local architecture

```mermaid
flowchart LR
  A[Browser interview UI] --> B[FastAPI]
  B --> C[Resume topic suggestions]
  B --> S[Session service]
  S --> Q[Curated question bank]
  S --> G[Rubric evaluator]
  G --> L[Optional local Ollama]
  G --> F[Keyword coverage fallback]
  S --> D[SQLite session storage]
```

## Run locally on Windows
Install 64-bit Python 3.12.

    setup.bat
    start.bat

Open http://127.0.0.1:8000. API documentation: http://127.0.0.1:8000/docs. First-time dependencies require internet; default keyword mode works without Ollama. For optional LLM grading install Ollama, download a local model and set LLM_MODEL in .env. For an 8 GB laptop, a smaller model can be tried before llama3; speed and memory vary.

Manual setup:

    py -3.12 -m venv .venv
    .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
    python main.py

The local session store is ignored by Git and stores answers and grades, not raw resumes. This is a single-user loopback application, not an authenticated multi-user platform.

## Project organization
```text
app/
  api.py              # Local FastAPI service, resume extraction
  bank.py             # Question and topic selection
  evaluator.py        # Local LLM / deterministic rubric evaluation
  store.py            # SQLite state and reports
  benchmark.py        # Grade range comparison
  static/             # Accessible HTML/CSS/JS UI
data/
  questions.json      # 32 questions with references and rubrics
  grade_cases.json    # 16 manually labeled answer score ranges
docs/                 # Validation and learning guide
results/              # Actual test and grade benchmark results
tests/                # Local unit and API tests
legacy/               # Original CLI implementation preserved
```

## Evaluation

    python -m unittest discover -s tests -v
    python -m app.benchmark
    python -m app.benchmark --llm --output results/grade_benchmark_llm.json

**Measured:** 14 automated tests passed, including adaptive session workflow, actual SQLite persistence, API resume upload, scoring validation, fallback and deletion. The keyword-based grader matched 13/16 manually assigned practice score ranges (81.25%). It can over-score keyword stuffing or contradictory answers and under-score paraphrases; this is an illustrative result, not a validated human-scoring correlation. The actual local LLM grader was not run here. Its validation logic was tested with deterministic mock output. The browser interface JavaScript passed a syntax check; interactive browser rendering was not tested.

See [validation](docs/VALIDATION.md) and [benchmark details](results/grade_benchmark.json).

## Limitations
Question selection is deterministic, not autonomous planning. Resume suggestions use terms, so they may miss skills or infer an irrelevant topic. Rubric keyword coverage and LLM decisions can be wrong; evidence quotes are checked for presence, not semantic entailment. Real LLM and larger independent grading datasets, human comparison, accessibility testing and end-to-end browser tests are still needed. No cloud deployment or paid APIs.
