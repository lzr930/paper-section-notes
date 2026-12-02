# Method

The Skill is a deterministic post-processor over the bundled `pdfdoc` parser.

1. **Parse** the PDF into pages, blocks, headings, sections, tables, figures, formulas and references. Each block already has `page`, `bbox`, `reading_order` and `section_id`.
2. **Align** blocks to sections using the parser's `section_id`. The note keeps the paper order; it does not re-cluster headings.
3. **Extract** the paper card with cue phrases for research question, data, methods, findings and limitations. A field with no matching sentence is written as an explicit absence, never as a nearby unrelated sentence.
4. **Summarize** each section with up to four extractive sentences. Selection uses position and section-role cue terms, then restores document order. Reference sections become a count plus the parsed reference records.
5. **Atomize** knowledge points into concept/method/finding/data units, deduplicated by normalized statement, each with one anchor.
6. **Check** section coverage, evidence coverage, quote fidelity, missing fields and contract resolution. Warnings go to `qa` and `uncertainty`.

The result is a note object, not a generated abstract: every sentence can be matched back to a source segment.
