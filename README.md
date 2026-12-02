# paper-notes

Section-aligned, evidence-anchored structured notes from a scientific PDF, delivered as an Agent Skill. The output follows the paper's own section order and keeps a page/bbox/segment anchor for every extractive claim.

## 中文速用

触发场景：需要论文卡片、章节摘要、知识点、结构化阅读笔记，或要求每条笔记都能回到原文章节、段落、页码或图表时。

```bash
python /skills/weekly-skill/scripts/build_notes.py --input /input --output /app/output
```

产物在 `/app/output`：`result.json` 同时保留 canonical 字段和 `case.json` 请求的字段；`notes.md` 是可直接阅读的版本；`sections.json`、`knowledge_points.json`、`segments.json` 可继续检索或加工。读不出的字段写 `null` 或明确的“未报告”，并进入 `qa.warnings` / `uncertainty`，不编造。

## Install

```bash
python -m pip install -r requirements.txt
# optional OCR backends
python -m pip install -r requirements-ocr.txt
```

Python 3.9+. Core dependencies: `pymupdf`, `pdfplumber`, `pypdf`.

## Run

```bash
python scripts/build_notes.py --input /input --work /app/work --output /app/output
```

Input directory: one PDF, optional `case.json`, optional `task.md`. If `case.json` has `output_contract`, the result keeps those names and records any unresolved field in `_contract_resolution.unresolved`.

Agent-authored overlay:

```bash
python scripts/build_notes.py --input /input --work /app/work --output /app/output --notes my_notes.json
```

The overlay can replace `paper_card` field values and a section's `summary`, `key_points` or `evidence`. Parser anchors are retained.

## Output

| File | Contents |
|---|---|
| `result.json` | Contract-resolved notes, paper card, sections, knowledge points, QA, uncertainty |
| `notes.md` | Human-readable notes in section order |
| `paper_card.json` | Paper card only |
| `sections.json` | Section notes with anchors |
| `knowledge_points.json` | Retrievable claims with anchors |
| `segments.json` | Parsed text segments used by the notes |
| `outline.json` | Parser-detected section outline |
| `document.json` | Full parser document model |
| `document.md` | Parser reading-order Markdown |

## Design

- **Section alignment**: sections are read from the parser's `section_id` and kept in paper order; no alphabetical or model-preferred reordering.
- **Extractive notes**: sentences are copied from the paper. Section summaries are selected by position and cue terms, then restored to document order.
- **Paper card**: title, authors, year, venue, DOI, research question, data, methods, findings, limitations, keywords and abstract summary. Each field has `field_evidence`; an absent field is stated as absent.
- **Knowledge points**: `concept`, `method`, `finding`, `data` units, capped to keep the note usable.
- **Evidence**: every anchor has `seg_id`, `block_id`, `page`, `bbox`, `section_id`, `quote`. Figures and tables carry their own page/bbox and caption.
- **Contract safety**: unknown requested fields are kept as `null` and listed, never dropped.
- **Status**: `success`, `partial`, `failed`; warnings do not become invented content.

## Tests and benchmark

```bash
python -m unittest tests.test_notes -v
python benchmark/run_benchmark.py
```

The test suite covers the sample paper, contract resolution, reference handling, failure mode, and Agent overlay. `benchmark/results.json` reports three bundled cases: two-column, three-column, and single-column.

Current sample result: 3 pages, 8 sections, 8/8 sections with evidence, 15 knowledge points, 0 missing key fields.

## Limits

- OCR is optional; a scanned PDF without OCR may be `partial`.
- Formulas are preserved as blocks, not solved.
- Table cells are represented by parser structure and caption; cell-level claims are not invented.
- Notes are a reading aid, not a substitute for the paper.
