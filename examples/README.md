# Examples

`sample_output/` is an illustrative run on the synthetic three-page fixture in `tests/sample_case/`. It is explicitly an example, not a formal hidden-case answer.

- `result.example.json` — canonical notes object with section anchors.
- `notes.example.md` — human-readable rendering.
- `paper_card.json`, `sections.json`, `knowledge_points.json`, `segments.json`, `outline.json` — split views for reuse.
- `document.json` / `document.md` — parser model used by the notes.

Run it yourself:

```bash
python scripts/build_notes.py --input tests/sample_case --work /tmp/paper-notes-work --output /tmp/paper-notes-out
```
