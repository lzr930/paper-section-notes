---
name: paper-notes
description: Build section-aligned, evidence-anchored structured notes from a scientific PDF. Use when a task asks for a paper card, section summaries, knowledge points, a reading note, or a reusable literature note that must stay traceable to the source.
---

# Paper Notes

Turn one scientific PDF into a note object that follows the paper's own section order. Every prose item is extractive and keeps the page, bounding box, block id and section id of the sentence it came from.

## When to use

- A paper card plus section-by-section notes are requested.
- Notes must be retrievable, comparable, or reusable by another agent.
- A reviewer must be able to jump from a note back to the page, paragraph or figure.
- The task supplies `case.json`, `task.md`, and a PDF in an input directory.

## Quick start

```bash
python scripts/build_notes.py --input /input --work /app/work --output /app/output
```

The command prints a small JSON summary and writes the contract files to `/app/output`.

Optional Agent-authored overlay:

```bash
python scripts/build_notes.py --input /input --work /app/work --output /app/output --notes my_notes.json
```

The overlay may set `paper_card` fields and replace a section's `summary`, `key_points` or `evidence`. It never removes parser anchors; use it only to improve wording, not to invent claims.

## Inputs

| Path | Required | Meaning |
|---|---|---|
| `case.json` | recommended | `case_id`, optional `output_contract`, optional metadata |
| `task.md` | optional | The user's note-taking instruction; kept for context |
| `*.pdf` | yes | Exactly one scientific PDF |

If `output_contract` is present as a list of names or a mapping, the builder keeps the canonical result and adds a `null` placeholder for every field it cannot resolve, recording the name in `_contract_resolution.unresolved`. It never silently drops a requested field.

## Output contract

`result.json` always contains these canonical fields:

| Field | Type | Meaning |
|---|---|---|
| `case_id` | string | From `case.json`, else empty |
| `status` | `success` / `partial` / `failed` | Whether notes and evidence were produced |
| `source` | object | PDF path/hash, page count, parser backend |
| `paper_card` | object | Title, authors, year, venue, DOI, research question, data, methods, findings, limitations, keywords, abstract summary, per-field evidence |
| `sections` | array | One entry per paper section, in paper order |
| `knowledge_points` | array | Small retrievable claims with type, term, statement, evidence |
| `notes_markdown` | string | Human-readable notes in section order |
| `structured_notes` | object | `paper_card` + `sections` + `knowledge_points` for agents |
| `summary` | string | Abstract-level summary |
| `figures` / `tables` | array | Captions and page/bbox anchors |
| `evidence` | array | Flattened section evidence |
| `qa` | object | Coverage counts, missing fields, anchor validity, warnings |
| `uncertainty` | array | Warning/error records with stable codes |
| `_contract_resolution` | object | Requested fields and unresolved names |
| `_run` | object | Start time, duration, Python/platform, command |

Common aliases are also populated when requested: `paper_card`, `sections`, `section_summaries`, `knowledge_points`, `notes`, `notes_markdown`, `structured_notes`, `summary`, `evidence`, `status`, `case_id`, `figures`, `tables`.

### Section entry

```json
{
  "section_id": "sec04",
  "title": "2 Method",
  "level": 1,
  "path": "2 Method",
  "role": "method",
  "page_start": 1,
  "page_end": 2,
  "summary": "Extractive sentences in paper order.",
  "key_points": [{"text": "...", "evidence": [{"page": 2, "bbox": [60, 300, 500, 340], "seg_id": "S017", "quote": "..."}]}],
  "evidence": [{"page": 2, "bbox": [60, 300, 500, 340], "seg_id": "S017", "quote": "..."}]
}
```

### Evidence anchor

Every anchor has `seg_id`, `block_id`, `page`, `bbox`, `section_id`, and a short `quote`. `bbox` is the parser's page coordinate box. If a downstream format needs a different coordinate system, preserve the numbers and label the system rather than recomputing silently.

## How the notes are built

1. Parse the PDF with the bundled `pdfdoc` engine: text blocks, headings, sections, tables, figures, formulas, references, page and bbox.
2. Rebuild section membership from the parser's `section_id`; do not reorder sections alphabetically or by model preference.
3. Extract the paper card from abstract, introduction, method and result sections using explicit cue phrases; if a field is absent, say so instead of filling it with an unrelated sentence.
4. Summarize each section with extractive sentences, preserving their order inside the section. Reference sections become a count plus the parsed reference records, not a fake summary.
5. Extract knowledge points as small claims with a type (`concept`, `method`, `finding`, `data`) and one anchor each.
6. Run self-checks: section count, sections with evidence, knowledge-point count, missing key fields, anchor completeness. Record warnings in `qa` and `uncertainty`.

## Status semantics

- `success`: text and at least one section with evidence were produced.
- `partial`: parsing produced some text but sections or evidence are incomplete.
- `failed`: no usable document model; `error` and uncertainty explain why.

A missing `limitations` field is a warning, not a failure. Do not turn a warning into a fabricated limitation.

## Hard rules

- Do not invent a sentence, number, author, year, DOI or citation.
- Do not silently drop an `output_contract` field.
- Do not merge sections across headings; the paper's order is the note's order.
- Do not use a figure caption as a result unless the caption itself states the result.
- Keep `case_id` stable across all outputs.
- If a page or bbox is unavailable, leave it `null` and add an uncertainty record; never guess coordinates.

## Files

| File | Purpose |
|---|---|
| `scripts/build_notes.py` | CLI entry point |
| `scripts/notes.py` | Section alignment, extraction, QA, markdown |
| `scripts/pdfdoc/` | Bundled PDF parsing engine |
| `tests/test_notes.py` | End-to-end and failure-mode tests |
| `tests/sample_case/` | Synthetic 3-page two-column paper |
| `examples/sample_output/` | Generated result for the sample |
| `arm_manifest.json` | ARM 1.1 manifest for the submission |
| `trace/trace.jsonl` | Execution trace |
| `GITHUB_URL.txt` | Public repository URL, first line |

## Limits

- Scanned PDFs need OCR; the parser's OCR path is optional and may be unavailable in a minimal environment.
- Complex equations are preserved as formula blocks, not interpreted mathematically.
- Tables are represented by captions and parser structure; cell-level claims are not invented.
- The note object is a reading aid, not a substitute for the paper. A human reviewer should still check the anchors.
