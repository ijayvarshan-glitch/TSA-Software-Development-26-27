# converts pdf into a 

import re
from collections import Counter, defaultdict
from typing import Any


STOPWORDS = {
    "about", "above", "after", "again", "against", "also", "although",
    "among", "because", "before", "being", "below", "between", "both",
    "could", "does", "doing", "during", "each", "either", "from",
    "further", "have", "having", "here", "into", "itself", "just",
    "more", "most", "other", "over", "same", "should", "some",
    "such", "than", "that", "their", "them", "there", "these",
    "they", "this", "those", "through", "under", "until", "very",
    "were", "what", "when", "where", "which", "while", "with",
    "would", "your", "chapter", "section", "figure", "table",
    "example", "page", "introduction", "conclusion",
    "equation", "shown", "following", "using", "used", "many",
    "much", "often", "however", "therefore", "thus",
    "then", "only", "every",
}

INVALID_TERM_WORDS = STOPWORDS | {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for",
    "he", "her", "him", "his", "how", "i", "if", "in", "is", "it",
    "its", "me", "my", "no", "nor", "not", "of", "on", "one", "or",
    "our", "out", "she", "so", "the", "to", "up", "us", "was", "we",
    "who", "whom", "whose", "why", "you",
}

WORD_RE = re.compile(r"\b[A-Za-z][A-Za-z'-]{2,}\b")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
DEFINITION_PATTERNS = [
    # "X is defined as ..." / "X is known as ..."
    re.compile(
        r"(?P<term>[A-Za-z][A-Za-z0-9'-]*(?:\s+[A-Za-z][A-Za-z0-9'-]*){0,4})"
        r"\s+(?:is|are)\s+(?:defined as|known as|called)\s+"
        r"(?P<rest>[^.!?]{8,260}[.!?])",
        re.IGNORECASE,
    ),
    # "X refers to ..." / "X means ..."
    re.compile(
        r"(?P<term>[A-Za-z][A-Za-z0-9'-]*(?:\s+[A-Za-z][A-Za-z0-9'-]*){0,4})"
        r"\s+(?:refers to|means)\s+"
        r"(?P<rest>[^.!?]{8,260}[.!?])",
        re.IGNORECASE,
    ),
    # "X is ..." (more ambiguous; deliberately lower evidence)
    re.compile(
        r"(?P<term>[A-Za-z][A-Za-z0-9'-]*(?:\s+[A-Za-z][A-Za-z0-9'-]*){0,3})"
        r"\s+(?:is|are)\s+"
        r"(?P<rest>(?:the|a|an|one|the process|a process|a type|the ability)"
        r"[^.!?]{8,220}[.!?])",
        re.IGNORECASE,
    ),
]


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _is_valid_term(term: str) -> bool:
    raw_words = [w.lower() for w in re.findall(r"[A-Za-z0-9'-]+", term)]
    if not raw_words:
        return False
    if raw_words[0] in INVALID_TERM_WORDS or raw_words[-1] in INVALID_TERM_WORDS:
        return False
    if all(w in INVALID_TERM_WORDS for w in raw_words):
        return False
    return True


def split_sentences(text: str) -> list[str]:
    cleaned = _clean_text(text)
    return [
        part.strip()
        for part in SENTENCE_RE.split(cleaned)
        if len(part.strip()) >= 25
    ]


def _looks_like_heading(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 90 or len(line.split()) > 12:
        return False
    if line[-1:] in ".!?;,":
        return False
    words = WORD_RE.findall(line)
    if not words or len(words) > 12:
        return False
    alpha = [char for char in line if char.isalpha()]
    if not alpha:
        return False
    uppercase_ratio = sum(char.isupper() for char in alpha) / len(alpha)
    title_case = sum(word[0].isupper() for word in words) >= max(1, len(words) - 1)
    return uppercase_ratio > 0.55 or title_case


def extract_pdf_pages(pdf_bytes: bytes) -> list[dict[str, Any]]:
    import fitz

    try:
        pdf = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError("The uploaded file could not be opened as a PDF.") from exc

    try:
        if pdf.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported yet.")
        if len(pdf) == 0:
            raise ValueError("The PDF does not contain any pages.")

        pages = []
        for index, page in enumerate(pdf):
            text = page.get_text("text").strip()
            # Prefer PDF typography when available: larger/bold spans are a
            # stronger heading signal than title-case heuristics alone.
            layout = page.get_text("dict")
            line_candidates = []
            font_sizes = []
            for block in layout.get("blocks", []):
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    line_text = "".join(span.get("text", "") for span in spans).strip()
                    if not line_text:
                        continue
                    size = max((float(span.get("size", 0)) for span in spans), default=0)
                    bold = any("bold" in str(span.get("font", "")).lower() for span in spans)
                    font_sizes.extend(float(span.get("size", 0)) for span in spans if span.get("text", "").strip())
                    line_candidates.append((line_text, size, bold))
            median_size = sorted(font_sizes)[len(font_sizes) // 2] if font_sizes else 0
            headings = []
            for line_text, size, bold in line_candidates:
                typographic_heading = (
                    len(line_text) <= 100 and len(line_text.split()) <= 12
                    and line_text[-1:] not in ".!?;,:"
                    and ((median_size and size >= median_size * 1.18) or bold)
                )
                if typographic_heading or _looks_like_heading(line_text):
                    if line_text not in headings:
                        headings.append(line_text)
            pages.append({
                "page": index + 1,
                "text": text,
                "character_count": len(text),
                "headings": headings,
            })
        return pages
    finally:
        pdf.close()


def validate_extracted_text(pages: list[dict[str, Any]]) -> None:
    total = sum(page.get("character_count", len(page.get("text", ""))) for page in pages)
    if total < 40:
        raise ValueError(
            "This PDF contains too little extractable text. "
            "It may be scanned or image-only; OCR is not included yet."
        )


def find_definitions(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    seen = set()

    for page in pages:
        for sentence in split_sentences(page.get("text", "")):
            if sentence.endswith("?"):
                continue

            for pattern_index, pattern in enumerate(DEFINITION_PATTERNS):
                match = pattern.search(sentence)
                if not match:
                    continue

                term = _clean_text(match.group("term")).strip(" ,:;")
                term = re.sub(r"^(?:the|a|an)\s+", "", term, flags=re.IGNORECASE)
                excerpt = _clean_text(sentence)
                key = (term.lower(), page["page"], excerpt.lower())
                if len(term) < 3 or key in seen or not _is_valid_term(term):
                    continue
                seen.add(key)

                # The first two patterns are more explicit than "X is ..."
                strength = "strong" if pattern_index < 2 else "moderate"
                results.append({
                    "term": term,
                    "explanation": excerpt,
                    "page": page["page"],
                    "evidence_type": "definition_pattern",
                    "evidence_strength": strength,
                })
                break

    return results


def find_heading_candidates(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    seen = set()

    for page in pages:
        for heading in page.get("headings", []):
            normalized = _clean_text(heading)
            words = WORD_RE.findall(normalized)
            if not 1 <= len(words) <= 8:
                continue
            if not _is_valid_term(normalized):
                continue

            key = normalized.lower()
            if key in seen:
                continue
            seen.add(key)
            results.append({
                "term": normalized,
                "page": page["page"],
                "evidence_type": "likely_heading",
                "evidence_strength": "moderate",
                "excerpt": normalized,
            })

    return results


def find_repeated_phrases(
    pages: list[dict[str, Any]],
    minimum_occurrences: int = 2,
) -> list[dict[str, Any]]:
    """
    Candidate 2- and 3-word phrases repeated in separate sentences.

    This is intentionally conservative and still not a true noun-phrase parser.
    """
    counts = Counter()
    phrase_pages = defaultdict(set)
    phrase_sentences = defaultdict(set)

    for page in pages:
        for sentence_index, sentence in enumerate(split_sentences(page.get("text", ""))):
            words = [w.lower() for w in WORD_RE.findall(sentence)]
            for size in (2, 3):
                for start in range(0, len(words) - size + 1):
                    phrase_words = words[start:start + size]
                    if phrase_words[0] in INVALID_TERM_WORDS or phrase_words[-1] in INVALID_TERM_WORDS:
                        continue
                    if any(word in STOPWORDS for word in phrase_words):
                        continue
                    phrase = " ".join(phrase_words)
                    if len(phrase) < 7:
                        continue
                    counts[phrase] += 1
                    phrase_pages[phrase].add(page["page"])
                    phrase_sentences[phrase].add((page["page"], sentence_index))

    candidates = []
    for phrase, count in counts.most_common(40):
        # Repetition in multiple sentences is required to avoid one-off phrases.
        if count < minimum_occurrences or len(phrase_sentences[phrase]) < 2:
            continue
        candidates.append({
            "term": phrase,
            "occurrences": count,
            "pages": sorted(phrase_pages[phrase]),
            "evidence_type": "repeated_phrase",
            "evidence_strength": "weak",
        })
    return candidates


def analyze_document(pages: list[dict[str, Any]]) -> dict[str, Any]:
    definitions = find_definitions(pages)
    headings = find_heading_candidates(pages)
    phrases = find_repeated_phrases(pages)

    concepts: dict[str, dict[str, Any]] = {}

    def add_concept(
        name: str,
        evidence: dict[str, Any],
        importance: str,
    ) -> None:
        key = _clean_text(name).lower()
        if not key:
            return

        if key not in concepts:
            concepts[key] = {
                "id": f"concept-{len(concepts) + 1}",
                "name": _clean_text(name),
                "importance": importance,
                "evidence_strength": evidence.get("evidence_strength", "weak"),
                "evidence": [],
                "source_pages": [],
            }

        concept = concepts[key]
        if importance == "high":
            concept["importance"] = "high"
        elif importance == "medium" and concept["importance"] != "high":
            concept["importance"] = "medium"

        if evidence.get("evidence_strength") == "strong":
            concept["evidence_strength"] = "strong"
        elif (
            evidence.get("evidence_strength") == "moderate"
            and concept["evidence_strength"] != "strong"
        ):
            concept["evidence_strength"] = "moderate"

        excerpt = evidence.get("explanation") or evidence.get("excerpt")
        pages_list = evidence.get("pages") or ([evidence["page"]] if "page" in evidence else [])

        for page_num in pages_list:
            item = {
                "type": evidence["evidence_type"],
                "page": page_num,
                "excerpt": excerpt or evidence.get("term", name),
                "strength": evidence.get("evidence_strength", "weak"),
            }
            if item not in concept["evidence"]:
                concept["evidence"].append(item)
            if page_num not in concept["source_pages"]:
                concept["source_pages"].append(page_num)


    for item in definitions:
        add_concept(item["term"], item, "high")
    for item in headings:
        add_concept(item["term"], item, "medium")
    for item in phrases:
        add_concept(item["term"], item, "candidate")

    ranked = sorted(
        concepts.values(),
        key=lambda c: (
            {"high": 0, "medium": 1, "candidate": 2}.get(c["importance"], 3),
            {"strong": 0, "moderate": 1, "weak": 2}.get(c["evidence_strength"], 3),
            -len(c["source_pages"]),
            c["name"].lower(),
        ),
    )

    return {
        "concepts": ranked,
        "definitions": definitions,
        "heading_candidates": headings,
        "repeated_phrase_candidates": phrases,
        "analysis_method": (
            "Explicit definition patterns, likely heading detection, and repeated "
            "2-3 word phrase frequency. Evidence strength is heuristic; no "
            "semantic model or prerequisite inference is used."
        ),
    }


def build_lesson(
    filename: str,
    pages: list[dict[str, Any]],
    analysis: dict[str, Any],
) -> dict[str, Any]:
    """Build a small number of continuous teaching sections from source pages.

    The full explanatory text remains the lesson basis. Concepts are evidence
    annotations, not a hardcoded list of topics or replacement lesson scripts.
    """
    scenes: list[dict[str, Any]] = []
    # Keep the experience coherent: one teaching section per source page, up to
    # six sections. A section may contain several spoken/written beats.
    for page in pages[:6]:
        # PDF extractors often place headings on their own lines. Remove those
        # lines from narration input so a title/subheading is not read aloud as
        # though it were part of the first body sentence.
        heading_lines = {str(item).strip().casefold() for item in page.get("headings", []) if str(item).strip()}
        body_lines = [line for line in str(page.get("text", "")).splitlines()
                      if line.strip().casefold() not in heading_lines]
        body_text = " ".join(line.strip() for line in body_lines if line.strip())
        sentences = [sentence for sentence in split_sentences(body_text) if not sentence.rstrip().endswith("?")]
        if not sentences:
            continue
        heading = next((str(item).strip() for item in page.get("headings", [])
                        if str(item).strip() and len(str(item).split()) <= 10), "")
        title = heading or f"Section {len(scenes) + 1}"
        explanation = " ".join(sentences[:18])
        scenes.append({
            "id": f"section-{len(scenes) + 1}",
            "title": title,
            "objective": "Understand the ideas and relationships presented in this section.",
            "explanation": explanation,
            "source_pages": [int(page["page"])],
            "evidence_strength": "source_text",
            "evidence_type": "page_text",
            "concepts": [
                {"id": concept["id"], "name": concept["name"],
                 "evidence_strength": concept["evidence_strength"]}
                for concept in analysis.get("concepts", [])
                if int(page["page"]) in concept.get("source_pages", [])
            ][:12],
        })

    if not scenes:
        raise ValueError("The PDF did not contain enough usable text to build a lesson.")

    # Use an author-provided question once, as a checkpoint at the end of the
    # continuous lesson. No repetitive quiz is fabricated for each section.
    source_questions = []
    for page in pages:
        for sentence in split_sentences(page.get("text", "")):
            if sentence.endswith("?") and len(sentence) >= 25:
                source_questions.append({"prompt": sentence, "source_pages": [int(page["page"])]})
    if source_questions:
        scenes[-1]["checkpoint"] = source_questions[0]

    return {
        "title": filename.rsplit(".", 1)[0],
        "scenes": scenes,
        "scene_count": len(scenes),
        "source_page_count": len(pages),
        "analysis_method": analysis["analysis_method"],
        "lesson_method": (
            "Teaching sections are built from extracted page text after removing detected standalone headings. "
            "The presenter converts the source into concise spoken beats and note-style board bullets; "
            "the wording is locally rule-based, not semantic generation. Only author-provided questions become checkpoints."
        )
    }
