"""Section-aligned paper notes from a parsed scientific PDF.

The parser supplies the document model: blocks carry page, bbox and section_id.
This module turns that model into a reusable note object.  It is deliberately
extractive: every sentence used in a note is copied from the paper and keeps the
anchor of the block it came from.  No sentence is invented to fill a field.
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

SECTION_ROLE_PATTERNS = [
    ("abstract", r"^abstract$"),
    ("introduction", r"^(?:\d+\.?\s*)?introduction$|^背景$|^引言$"),
    ("related", r"related work|background|literature review|相关工作"),
    ("method", r"method|methodology|approach|materials and methods|experimental|方法|材料与方法"),
    ("results", r"result|evaluation|experiment|结果|实验"),
    ("discussion", r"discussion|讨论"),
    ("conclusion", r"conclusion|concluding|summary|结论|总结"),
    ("references", r"reference|bibliography|参考文献"),
    ("appendix", r"appendix|supplement|附录"),
]

STOPWORDS = set("""
a an the and or but if then than that this these those we our us it its their they them
of in on for to from with by as at is are was were be been being have has had do does did
not no can could may might should would will just also more most less least such using used use
paper study results method methods approach data show shows shown find finds found propose proposed
we our this that these those which who whom what when where why how all any both each few other
abstract introduction conclusion references figure figures table tables section sections
describe describes presented presents proposed proposes paper's study's
""".split())

ABBREV = re.compile(r"\b(?:e\.g|i\.e|et al|Fig|Figs|Eq|Eqs|Dr|Prof|vs|etc|Sec|Ref)\.$", re.I)


def load_json(path: str, default: Any = None) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def clean(text: Any) -> str:
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def sentences(text: str) -> List[str]:
    text = clean(text)
    if not text:
        return []
    # Protect common abbreviations before splitting, then restore.
    protected: List[str] = []

    def hold(match: re.Match) -> str:
        protected.append(match.group(0))
        return f"__ABBR{len(protected) - 1}__"

    text = ABBREV.sub(hold, text)
    parts = re.split(r"(?<=[.!?。！？])\s+(?=[A-Z0-9(\[\u4e00-\u9fff])", text)
    out: List[str] = []
    for part in parts:
        for i, value in enumerate(protected):
            part = part.replace(f"__ABBR{i}__", value)
        part = clean(part)
        if part:
            out.append(part)
    return out


def words(text: str) -> List[str]:
    return re.findall(r"[A-Za-z][A-Za-z0-9'\-]{2,}", text.lower())


def role_for(title: str) -> str:
    low = clean(title).lower()
    for role, pattern in SECTION_ROLE_PATTERNS:
        if re.search(pattern, low, re.I):
            return role
    return "other"


def anchor(seg: Dict[str, Any], quote: Optional[str] = None) -> Dict[str, Any]:
    return {
        "seg_id": seg.get("seg_id"),
        "block_id": seg.get("block_id"),
        "page": seg.get("page"),
        "bbox": seg.get("bbox"),
        "section_id": seg.get("section_id"),
        "quote": clean(quote if quote is not None else seg.get("text", ""))[:500],
    }


def anchor_label(a: Dict[str, Any]) -> str:
    bbox = a.get("bbox") or []
    box = ",".join(str(x) for x in bbox) if isinstance(bbox, list) else str(bbox)
    return f"p.{a.get('page')} bbox=[{box}] {a.get('seg_id', '')}".strip()


def build_segments(document: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    sections = {s.get("id"): s for s in document.get("sections", [])}
    segments: List[Dict[str, Any]] = []
    used_sections: List[str] = []
    for index, block in enumerate(document.get("blocks", [])):
        text = clean(block.get("text"))
        if not text:
            continue
        btype = block.get("type", "paragraph")
        if btype in ("footnote", "other") and len(text) < 4:
            continue
        sid = block.get("section_id") or ""
        sec = sections.get(sid, {})
        if sid and sid not in used_sections:
            used_sections.append(sid)
        segments.append({
            "seg_id": f"S{len(segments) + 1:03d}",
            "block_id": block.get("id"),
            "type": btype,
            "text": text,
            "page": block.get("page"),
            "bbox": block.get("bbox"),
            "section_id": sid,
            "section_title": sec.get("title", ""),
            "section_path": sec.get("path", ""),
            "level": block.get("level", 0),
            "number": block.get("number", ""),
            "order": block.get("reading_order", index),
            "translatable": btype not in ("reference", "formula"),
            "protected_tokens": re.findall(
                r"(?:\[\d+(?:[-,]\d+)*\]|\([A-Z][A-Za-z]+ et al\.,? \d{4}\)|"
                r"\b(?:Fig(?:ure)?|Table|Eq(?:uation)?)\.?\s*\d+[A-Za-z]?|"
                r"\$[^$]{1,120}\$|\b\d+(?:\.\d+)?\s*(?:%|mg|g|kg|ml|L|mm|cm|m|s|ms|h|K|°C|MPa|kPa|Hz|kHz|MHz|GHz)\b)",
                text,
            ),
        })
    # Merge a parser-split continuation when it is an immediate paragraph fragment.
    merged: List[Dict[str, Any]] = []
    for seg in segments:
        if (
            merged
            and seg["type"] == "paragraph"
            and merged[-1]["type"] == "paragraph"
            and seg["section_id"] == merged[-1]["section_id"]
            and len(seg["text"]) < 120
            and not re.match(r"^(?:Figure|Table|Fig\.|Tab\.)\s*\d+", seg["text"], re.I)
        ):
            prev = merged[-1]
            if prev["text"].rstrip().endswith((".", "。", "!", "?", "！", "？")):
                merged.append(seg)
            else:
                prev["text"] = clean(prev["text"] + " " + seg["text"])
                prev["bbox"] = [
                    min(prev["bbox"][0], seg["bbox"][0]),
                    min(prev["bbox"][1], seg["bbox"][1]),
                    max(prev["bbox"][2], seg["bbox"][2]),
                    max(prev["bbox"][3], seg["bbox"][3]),
                ]
                prev["protected_tokens"] = list(dict.fromkeys(prev["protected_tokens"] + seg["protected_tokens"]))
        else:
            merged.append(seg)
    return merged, [sections[s] for s in used_sections if s in sections]


def section_segments(segments: Iterable[Dict[str, Any]], section_id: str) -> List[Dict[str, Any]]:
    return [s for s in segments if s.get("section_id") == section_id and s.get("type") in ("paragraph", "abstract", "heading")]


def sentence_records(segments: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for seg in segments:
        if seg.get("type") in ("reference", "formula"):
            continue
        for sent in sentences(seg.get("text", "")):
            if len(sent) < 25:
                continue
            out.append({"text": sent, "seg": seg})
    return out


def rank_sentences(records: List[Dict[str, Any]], keywords: List[str], limit: int) -> List[Dict[str, Any]]:
    if not records:
        return []
    kws = [k.lower() for k in keywords]
    scored: List[Tuple[float, int, Dict[str, Any]]] = []
    for idx, rec in enumerate(records):
        low = rec["text"].lower()
        score = 0.0
        if idx == 0:
            score += 3.0
        if idx == len(records) - 1:
            score += 1.0
        score += sum(2.0 for kw in kws if kw and kw in low)
        score += min(2.0, len(rec["text"]) / 220.0)
        if re.search(r"\b(?:we|this paper|our)\b", low):
            score += 0.8
        if 40 <= len(rec["text"]) <= 420:
            score += 0.6
        scored.append((score, idx, rec))
    selected: List[Tuple[int, Dict[str, Any]]] = []
    seen: set = set()
    for score, idx, rec in sorted(scored, key=lambda x: (-x[0], x[1])):
        key = re.sub(r"\W+", "", rec["text"].lower())[:160]
        if key in seen:
            continue
        seen.add(key)
        selected.append((idx, rec))
        if len(selected) >= limit:
            break
    # Selected sentences keep document order, not score order.
    return [rec for _, rec in sorted(selected, key=lambda x: x[0])]


def best_field(records: List[Dict[str, Any]], patterns: List[str], limit: int = 2, fallback: bool = False) -> Tuple[str, List[Dict[str, Any]]]:
    chosen: List[Dict[str, Any]] = []
    for rec in records:
        low = rec["text"].lower()
        if any(re.search(p, low, re.I) for p in patterns):
            chosen.append(rec)
        if len(chosen) >= limit:
            break
    if not chosen and fallback and records:
        chosen = records[:1]
    text = " ".join(r["text"] for r in chosen).strip()
    return text, [anchor(r["seg"], r["text"]) for r in chosen]


def top_keywords(text: str, limit: int = 8) -> List[str]:
    counts = Counter(w for w in words(text) if w not in STOPWORDS and len(w) > 3)
    return [w for w, _ in counts.most_common(limit)]


def make_notes(document: Dict[str, Any], case: Dict[str, Any], task_md: str = "") -> Dict[str, Any]:
    segments, used_sections = build_segments(document)
    all_sentences = sentence_records(segments)
    title = clean(document.get("metadata", {}).get("title") or "")
    if not title:
        title_block = next((s for s in segments if s["type"] == "title"), None)
        title = title_block["text"] if title_block else clean(case.get("title", "")) or "Untitled paper"
    authors = clean(document.get("metadata", {}).get("author") or "")
    if not authors:
        authors = next((s["text"] for s in segments if s["type"] == "authors"), "")
    abstract_seg = next((s for s in segments if s["type"] == "abstract"), None)
    abstract = abstract_seg["text"] if abstract_seg else ""
    if not abstract:
        abstract = next((s["text"] for s in segments if s["section_id"] and "abstract" in s["section_title"].lower()), "")
    abstract_sents = sentence_records([abstract_seg]) if abstract_seg else []
    if not abstract_sents:
        abstract_sents = all_sentences[:4]

    # Section-aware sentence pools.
    by_role: Dict[str, List[Dict[str, Any]]] = {}
    for sec in used_sections:
        role = role_for(sec.get("title", ""))
        by_role.setdefault(role, []).extend(sentence_records(section_segments(segments, sec.get("id"))))

    intro = by_role.get("introduction", []) + by_role.get("abstract", [])
    methods = by_role.get("method", []) + by_role.get("experimental", [])
    results = by_role.get("results", []) + by_role.get("conclusion", [])
    discussion = by_role.get("discussion", []) + by_role.get("conclusion", [])

    rq, rq_ev = best_field(
        intro or abstract_sents,
        [r"research question", r"we (?:study|investigate|examine|address|ask|describe|present|propose|develop)", r"this (?:paper|study) (?:aims|asks|investigates|addresses|describes|presents|proposes)", r"objective", r"aim of", r"here we"],
        2,
        fallback=True,
    )
    if not rq:
        rq, rq_ev = best_field(abstract_sents, [r"."], 1, fallback=True)
    if not rq:
        rq = "No explicit research question was found in the parsed sections."
        rq_ev = []
    data, data_ev = best_field(
        methods + abstract_sents,
        [r"\bdata(?:set|sets)?\b", r"\bcorpus\b", r"\btest set\b", r"\bbenchmark\b", r"\bsample", r"\bparticipants?\b", r"\bcollected\b", r"\bimages?\b", r"\barticles?\b", r"\brecords?\b"],
        2,
    )
    method_text, method_ev = best_field(
        methods or abstract_sents,
        [r"\bmethod", r"\bapproach", r"\balgorithm\b", r"\bmodel\b", r"\bframework\b", r"\bpipeline\b", r"we (?:propose|use|develop|build|apply|introduce)", r"\b(?:first|second|third|then|next|finally)\b", r"\bstage"],
        3,
    )
    findings, findings_ev = best_field(
        results or abstract_sents,
        [r"\bresults?\b", r"\bwe (?:find|show|observe|demonstrate)\b", r"\bimprov", r"\bachiev", r"\boutperform", r"\baccuracy\b", r"\bperformance\b", r"\brecovered\b", r"\berror", r"\d+(?:\.\d+)?\s*%", r"\bcorrect(?:ly)?\b", r"\bplaced\b", r"\bhigher\b", r"\blower\b"],
        3,
    )
    limitations, limitations_ev = best_field(
        discussion,
        [r"\blimitation", r"\bfuture work\b", r"\bdrawback", r"\bcaveat", r"\bcannot\b", r"\bfail", r"\bhowever\b"],
        2,
    )
    if not limitations:
        limitations = "No explicit limitation statement was found in the parsed sections."
        limitations_ev = []
    if not data:
        data = "No explicit dataset or sample description was found in the parsed sections."
    if not method_text:
        method_text = "No explicit method statement was found in the parsed sections."

    keywords = []
    for seg in segments[:8]:
        if seg["type"] in ("abstract", "title", "heading"):
            keywords.extend(top_keywords(seg["text"], 6))
    keywords = list(dict.fromkeys(keywords))[:8]
    if not keywords:
        keywords = top_keywords(" ".join(s["text"] for s in segments[:20]), 8)

    year = ""
    for value in [document.get("metadata", {}).get("creationDate", ""), case.get("year", ""), title, abstract]:
        m = re.search(r"\b(19|20)\d{2}\b", str(value))
        if m:
            year = m.group(0)
            break
    doi = ""
    for value in [document.get("metadata", {}), case]:
        for key in ("doi", "DOI"):
            if value.get(key):
                doi = clean(value[key])
                break
        if doi:
            break

    paper_card = {
        "title": title,
        "authors": authors,
        "year": year,
        "venue": clean(document.get("metadata", {}).get("subject") or ""),
        "doi": doi,
        "research_question": rq,
        "data": data,
        "methods": method_text,
        "findings": findings,
        "limitations": limitations,
        "keywords": keywords,
        "abstract_summary": " ".join(x["text"] for x in abstract_sents[:3]),
        "field_evidence": {
            "research_question": rq_ev,
            "data": data_ev,
            "methods": method_ev,
            "findings": findings_ev,
            "limitations": limitations_ev,
        },
    }

    # Section notes, each with its own anchor set.
    section_notes: List[Dict[str, Any]] = []
    for order, sec in enumerate(used_sections, start=1):
        sid = sec.get("id", "")
        sec_segs = section_segments(segments, sid)
        role = role_for(sec.get("title", ""))
        records = sentence_records(sec_segs)
        if role == "references":
            refs = [s for s in segments if s.get("section_id") == sid and s.get("type") == "reference"]
            summary = f"Reference list: {len(refs)} entries; bibliographic details are preserved in the parsed document." if refs else "Reference section."
            points = []
            evidence = [anchor(refs[0], refs[0]["text"])] if refs else ([anchor(sec_segs[0])] if sec_segs else [])
        elif not records:
            # Keep the heading itself as an anchor for an empty section.
            heading = next((s for s in segments if s.get("section_id") == sid and s.get("type") == "heading"), None)
            evidence = [anchor(heading)] if heading else []
            summary = clean(sec.get("title", ""))
            points: List[Dict[str, Any]] = []
        else:
            chosen = rank_sentences(records, [role, "we", "result", "method", "conclusion"], 4)
            summary = " ".join(r["text"] for r in chosen)
            points = [{"text": r["text"], "evidence": [anchor(r["seg"], r["text"])]} for r in chosen]
            evidence = []
            seen_seg: set = set()
            for r in chosen:
                if r["seg"]["seg_id"] in seen_seg:
                    continue
                seen_seg.add(r["seg"]["seg_id"])
                evidence.append(anchor(r["seg"], r["text"]))
        section_notes.append({
            "section_id": sid,
            "title": clean(sec.get("title", "")),
            "level": sec.get("level", 1),
            "path": sec.get("path", ""),
            "role": role,
            "page_start": sec.get("page_start"),
            "page_end": sec.get("page_end"),
            "summary": summary,
            "key_points": points,
            "evidence": evidence,
        })

    # Knowledge points: small retrievable units, each with a source anchor.
    knowledge_points: List[Dict[str, Any]] = []
    seen_kp: set = set()

    def add_kp(kind: str, term: str, statement: str, rec: Dict[str, Any]) -> None:
        statement = clean(statement)
        if len(statement) < 30:
            return
        key = re.sub(r"\W+", "", statement.lower())[:180]
        if key in seen_kp:
            return
        seen_kp.add(key)
        knowledge_points.append({
            "id": f"KP{len(knowledge_points) + 1:02d}",
            "type": kind,
            "term": clean(term)[:120],
            "statement": statement,
            "section_id": rec["seg"].get("section_id", ""),
            "evidence": [anchor(rec["seg"], rec["text"])],
        })

    for rec in all_sentences:
        low = rec["text"].lower()
        if re.search(r"\b(?:is|are|refers? to|we define|defined as|means)\b", low) and len(rec["text"]) < 360:
            add_kp("concept", rec["text"].split(" is ", 1)[0].split(" refers", 1)[0][:80], rec["text"], rec)
        elif re.search(r"\bwe (?:propose|develop|introduce|present|use|apply)\b", low):
            add_kp("method", rec["text"][:80], rec["text"], rec)
        elif re.search(r"\bwe (?:find|show|observe|demonstrate)\b|\bresults? (?:show|indicate|suggest)\b", low):
            add_kp("finding", rec["text"][:80], rec["text"], rec)
        elif re.search(r"\b(?:dataset|corpus|sample|participants?)\b", low):
            add_kp("data", rec["text"][:80], rec["text"], rec)
        if len(knowledge_points) >= 24:
            break

    # Tables and figures are first-class evidence records, not prose.
    figures = []
    for fig in document.get("figures", []):
        figures.append({
            "figure_id": fig.get("id"),
            "page": fig.get("page"),
            "bbox": fig.get("bbox"),
            "caption": clean(fig.get("caption", "")),
            "kind": fig.get("kind", "raster"),
        })
    tables = []
    for table in document.get("tables", []):
        tables.append({
            "table_id": table.get("id"),
            "page": table.get("page"),
            "bbox": table.get("bbox"),
            "caption": clean(table.get("caption", "")),
            "n_rows": table.get("n_rows"),
            "n_cols": table.get("n_cols"),
            "header_rows": table.get("header_rows", 0),
        })

    def missing(value: Any) -> bool:
        return not value or str(value).startswith("No explicit ")

    qa = {
        "section_count": len(section_notes),
        "sections_with_summary": sum(1 for s in section_notes if s["summary"]),
        "sections_with_evidence": sum(1 for s in section_notes if s["evidence"]),
        "knowledge_point_count": len(knowledge_points),
        "missing_key_fields": [k for k in ("research_question", "data", "methods", "findings") if missing(paper_card.get(k))],
        "anchors_valid": all(
            a.get("page") is not None and a.get("bbox")
            for s in section_notes for a in s["evidence"]
        ) and all(
            a.get("page") is not None and a.get("bbox")
            for kp in knowledge_points for a in kp["evidence"]
        ),
        "warnings": [],
    }
    if not section_notes:
        qa["warnings"].append("no sections were detected")
    for field in qa["missing_key_fields"]:
        qa["warnings"].append(f"{field} was not explicitly reported")
    if not limitations_ev:
        qa["warnings"].append("limitations were not explicitly stated")

    status = "success"
    if not segments or not title:
        status = "failed"
    elif not section_notes or not qa["sections_with_evidence"]:
        status = "partial"

    notes_md = render_markdown(case, paper_card, section_notes, knowledge_points, qa, figures, tables)
    result = {
        "case_id": case.get("case_id", ""),
        "status": status,
        "source": {
            "pdf": document.get("source", ""),
            "sha256": document.get("sha256", ""),
            "pages": document.get("page_count", 0),
            "backend": document.get("backend", ""),
        },
        "paper_card": paper_card,
        "sections": section_notes,
        "section_summaries": section_notes,
        "segments": segments,
        "knowledge_points": knowledge_points,
        "notes_markdown": notes_md,
        "notes": notes_md,
        "structured_notes": {
            "paper_card": paper_card,
            "sections": section_notes,
            "knowledge_points": knowledge_points,
        },
        "summary": paper_card.get("abstract_summary", ""),
        "figures": figures,
        "tables": tables,
        "evidence": [a for s in section_notes for a in s["evidence"]],
        "qa": qa,
        "uncertainty": [
            {"code": w.replace(" ", "_"), "message": w, "severity": "warning"}
            for w in qa["warnings"]
        ],
    }
    return result


def render_markdown(case: Dict[str, Any], card: Dict[str, Any], sections: List[Dict[str, Any]], points: List[Dict[str, Any]], qa: Dict[str, Any], figures: List[Dict[str, Any]], tables: List[Dict[str, Any]]) -> str:
    lines: List[str] = [f"# {card.get('title') or 'Paper notes'}", ""]
    lines += [
        f"- **Case**: `{case.get('case_id', '')}`",
        f"- **Authors**: {card.get('authors') or 'not reported'}",
        f"- **Year**: {card.get('year') or 'not reported'}",
        f"- **Venue**: {card.get('venue') or 'not reported'}",
        f"- **DOI**: {card.get('doi') or 'not reported'}",
        f"- **Keywords**: {', '.join(card.get('keywords') or []) or 'not reported'}",
        "",
        "## Paper card",
        "",
        f"**Research question** — {card.get('research_question') or 'not explicitly reported'}",
        "",
        f"**Data** — {card.get('data') or 'not explicitly reported'}",
        "",
        f"**Methods** — {card.get('methods') or 'not explicitly reported'}",
        "",
        f"**Findings** — {card.get('findings') or 'not explicitly reported'}",
        "",
        f"**Limitations** — {card.get('limitations') or 'not explicitly reported'}",
        "",
        "## Section notes",
        "",
    ]
    for sec in sections:
        lines.append(f"### {sec.get('title') or sec.get('section_id')}")
        lines.append("")
        lines.append(sec.get("summary") or "_No extractable prose in this section._")
        lines.append("")
        if sec.get("evidence"):
            lines.append("Evidence: " + "; ".join(anchor_label(a) for a in sec["evidence"]))
            lines.append("")
    lines += ["## Knowledge points", ""]
    if not points:
        lines.append("_No extractable knowledge points._")
    for kp in points:
        lines.append(f"- **{kp['id']} · {kp['type']} · {kp.get('term') or 'item'}** — {kp['statement']}  ")
        if kp.get("evidence"):
            lines.append(f"  Evidence: {anchor_label(kp['evidence'][0])}")
    lines += ["", "## Figures and tables", ""]
    for fig in figures:
        lines.append(f"- Figure `{fig.get('figure_id')}` (p.{fig.get('page')}) — {fig.get('caption') or 'caption not detected'}")
    for table in tables:
        lines.append(f"- Table `{table.get('table_id')}` (p.{table.get('page')}) — {table.get('caption') or 'caption not detected'}")
    lines += ["", "## Self-check", ""]
    lines.append(f"- Status: `{qa.get('section_count', 0)}` sections; `{qa.get('sections_with_evidence', 0)}` with evidence; `{qa.get('knowledge_point_count', 0)}` knowledge points.")
    lines.append(f"- Missing key fields: {', '.join(qa.get('missing_key_fields') or []) or 'none'}.")
    if qa.get("warnings"):
        lines.append("- Warnings: " + "; ".join(qa["warnings"]))
    lines.append("")
    return "\n".join(lines)


def resolve_contract(result: Dict[str, Any], case: Dict[str, Any]) -> Dict[str, Any]:
    raw = case.get("output_contract") or case.get("contract") or case.get("output")
    fields: List[str] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                fields.append(item)
            elif isinstance(item, dict):
                name = item.get("name") or item.get("key") or item.get("field")
                if name:
                    fields.append(str(name))
    elif isinstance(raw, dict):
        nested = raw.get("fields")
        if isinstance(nested, list):
            for item in nested:
                if isinstance(item, str):
                    fields.append(item)
                elif isinstance(item, dict):
                    name = item.get("name") or item.get("key") or item.get("field")
                    if name:
                        fields.append(str(name))
        elif isinstance(nested, dict):
            fields = [str(k) for k in nested.keys()]
        else:
            fields = [str(k) for k in raw.keys() if k not in ("description", "notes")]
    alias = {
        "paper_card": ["paper_card", "papercard", "card", "论文卡片"],
        "sections": ["sections", "section_notes", "section_summaries", "章节笔记"],
        "knowledge_points": ["knowledge_points", "knowledge", "知识点"],
        "notes_markdown": ["notes_markdown", "notes", "markdown", "structured_notes", "结构化笔记"],
        "summary": ["summary", "abstract_summary", "摘要"],
        "evidence": ["evidence", "sources", "证据"],
        "status": ["status", "运行状态"],
        "case_id": ["case_id", "id"],
        "figures": ["figures", "图表"],
        "tables": ["tables", "表格"],
    }
    # Resolve every requested field through its canonical name, then write the
    # requested spelling back so a consumer can read the exact key it asked for.
    unresolved: List[str] = []
    for original in fields:
        key = re.sub(r"\s+", "_", original.strip().lower())
        canonical = None
        for name, names in alias.items():
            if key == name or key in {re.sub(r"\s+", "_", n.lower()) for n in names}:
                canonical = name
                break
        if canonical and canonical in result:
            result[original] = result[canonical]
        elif original in result:
            continue
        else:
            result[original] = None
            unresolved.append(original)
    result["_contract_resolution"] = {"fields": fields, "unresolved": unresolved}
    return result
