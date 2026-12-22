# SmartHire: technical learning and validation

## Actual local validation
- 14 automated unit/API tests passed using real FastAPI and SQLite. The LLM adapter path used explicitly injected test responses.
- 32 curated questions, 8 topics, three difficulty levels.
- 16 manually labeled example answers: keyword coverage matched 13 expected score ranges (81.25%). See the per-answer results, including the contradiction and keyword-stuffing cases it over-scores. This is a small illustrative rubric experiment, not independent human grading or a hiring accuracy metric.
- Real Ollama generation was not executed; JavaScript syntax was checked, but there was no interactive browser test.

## Learning choices
- A question bank makes evaluation reproducible; generating unlimited questions with an LLM may increase variation but makes question quality less predictable.
- A structured rubric defines explicit expected concepts; the score is derived from covered points, not an unconstrained number in a text response.
- Fallback keyword matching is lightweight and understandable, but cannot assess negation or deep meaning; alternatives are semantic similarity, cross-encoder/NLI checks, or local LLM judging benchmarked against humans.
- Validate JSON structure, point identifiers and quotes from the answer before accepting model grading. This cannot guarantee that a quote entails the expected concept.
- Adaptive question selection favors weaker topics after low or moderate practice scores and adjusts difficulty, with deterministic behavior and no repeated questions. This is practice support, not a hiring algorithm.
- SQLite keeps local sessions after restart; ordinary SQL tables or an encrypted local store are alternatives when scaling or handling sensitive data.
- Resume keyword extraction is local and discards the input after topic selection. An embedding-based or LLM-based skill extractor might recognize synonyms better, but would introduce more model resource use and privacy considerations.

## Before a resume-ready demo
Run the local UI, resume upload, answer/report/delete flow, and optional real Ollama grading. Then compare actual human ratings with model/heuristic ratings on a fresh set of answers covering paraphrases, contradictions, incomplete responses and prompt-injection attempts. Report separate accuracy/range agreement for each mode and never count keyword fallback as an LLM success.
