# Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| `status=failed` | No PDF, encrypted PDF, or no text layer | Check `/input`; enable OCR with `--ocr on` if the OCR extra is installed. The result still records `parse_failed`. |
| `status=partial`, `sections=[]` | Text layer exists but no headings were detected | Inspect `document.md`; add a case-specific heading map only if the task supplies one. Keep the partial status honest. |
| Section summaries are too generic | Heading text is not descriptive | Use `role` and `key_points`; the Agent overlay can improve prose while keeping anchors. |
| A field says “No explicit …” | The paper never states it | Do not fill it with an unrelated sentence. Report it as a limitation of the note. |
| `unresolved` is non-empty | The contract asks for a field with no canonical mapping | Read the field name; add an alias in `scripts/notes.py` only if the mapping is truly equivalent. |
| Figure/table caption missing | Parser did not associate a caption | Keep the page/bbox; report the missing caption in `uncertainty`. |
| Scan is slow | OCR runs per page | Set `--max-pages` for a quick partial note, or use `--ocr off` when a text layer exists. |

Do not fabricate coordinates or a citation to make a warning disappear.
