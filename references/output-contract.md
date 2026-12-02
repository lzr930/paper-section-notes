# Output contract

Canonical fields written on every run:

- `case_id`, `status`, `source`
- `paper_card` — title, authors, year, venue, DOI, research_question, data, methods, findings, limitations, keywords, abstract_summary, field_evidence
- `sections[]` — section_id, title, level, path, role, page_start, page_end, summary, key_points[], evidence[]
- `knowledge_points[]` — id, type, term, statement, section_id, evidence[]
- `notes_markdown`, `notes`, `structured_notes`, `summary`
- `figures[]`, `tables[]`, `evidence[]`
- `qa`, `uncertainty`, `_contract_resolution`, `_run`, `artifacts`

Each anchor has `seg_id`, `block_id`, `page`, `bbox`, `section_id`, `quote`.

## Contract resolution

If `case.json` contains `output_contract`, it may be:

```json
["case_id", "paper_card", "section_notes"]
```

or:

```json
{"fields": ["case_id", "paper_card", "section_notes"]}
```

Every requested spelling is copied from its canonical field. A requested field with no canonical equivalent is written as `null` and listed in `_contract_resolution.unresolved`. The builder never drops a requested key silently.

## Status

- `success` — notes and at least one section with evidence.
- `partial` — text exists but sections/evidence are incomplete.
- `failed` — no usable document model; see `error` and `uncertainty`.
