# Version 1 of pipeline: deterministic local presenter
# compresses and rewrites common explanatory constructions of sentences
# generates bullet points + diagrams from ideas from the source

from __future__ import annotations

import re
from typing import Any

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9_'-]*")
_DEFINITION = re.compile(
    r"^(?P<term>[A-Za-z][A-Za-z0-9_ -]{1,45}?)\s+(?:is|are)\s+(?P<rest>.+)$", re.I
)
_RELATIONS = (
    re.compile(r"(?P<a>[A-Z][A-Za-z0-9 -]{1,35}?)\s+(?:causes|leads to|results in)\s+(?P<b>[A-Z][A-Za-z0-9 -]{1,50}?)(?:[.,;]|$)", re.I),
    re.compile(r"(?P<a>[A-Z][A-Za-z0-9 -]{1,35}?)\s+(?:consists of|is made up of|includes)\s+(?P<b>[A-Z][A-Za-z0-9 ,&-]{1,50}?)(?:[.!?;]|$)", re.I),
)


def _sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", str(text or "")).strip()
    return [s.strip() for s in _SENTENCE.split(normalized) if len(s.strip()) >= 18]



def _trim_clause(text: str, limit: int = 105) -> str:
    text = re.sub(r"\s+", " ", text).strip(" ,:;.-")
    text = re.sub(
        r"^(?:and|but|so|because|therefore|however)\s+",
        "",
        text,
        flags=re.I,
    )
    return text[0].upper() + text[1:] if text else text


def _note_items(sentence: str) -> list[str]:
    """Produce compact board notes rather than copying a full source sentence."""
    s = sentence.strip().rstrip(".!? ")
    s = re.sub(r"^(?:according to the text,?\s*|the text explains that\s*|it is important to note that\s*)", "", s, flags=re.I)
    # Break explanatory sentences into small note-sized clauses
    pieces = re.split(r"\s*[,;:]\s*|\s+so\s+|\s+because\s+", s, flags=re.I)
    notes: list[str] = []
    for piece in pieces:
        piece = _trim_clause(piece, 78)
        if len(piece) >= 9 and piece.lower() not in {n.lower() for n in notes}:
            notes.append(piece)
        if len(notes) == 3:
            break
    if not notes:
        notes = [_trim_clause(s, 78)]
    # A definition is more useful in note form as a term / meaning pair.
    match = _DEFINITION.match(s)
    if match and len(match.group("term").split()) <= 6 and match.group("term").split()[0].lower() not in {"when", "if", "for", "while", "unless"}:
        term = match.group("term").strip()
        rest = match.group("rest").strip().rstrip(".!?")
        if 5 < len(rest) <= 100:
            notes = [f"{term}: {rest[0].lower() + rest[1:]}"]
    return notes


def _spoken_version(sentence: str) -> str:
    """Lightly paraphrase common explanatory patterns without inventing facts."""
    s = re.sub(r"\s+", " ", sentence).strip().rstrip(".!? ")
    rules: list[tuple[str, str]] = [
        (r"^(?P<term>.+?)\s+is defined as\s+(?P<rest>.+)$", r"\g<term> means \g<rest>"),
        (r"^(?P<term>.+?)\s+refers to\s+(?P<rest>.+)$", r"\g<term> is another way of describing \g<rest>"),
        (r"^(?P<term>.+?)\s+is called\s+(?P<name>.+)$", r"The name for \g<term> is \g<name>"),
        (r"^(?P<term>.+?)\s+is a measure of\s+(?P<rest>.+)$", r"\g<term> gives us a way to measure \g<rest>"),
        (r"^(?P<term>[A-Za-z][A-Za-z0-9' -]{0,35})\s+is a[n]?\s+(?P<rest>.+)$", r"Think of \g<term> as a kind of \g<rest>"),
        (r"^(?P<term>.+?)\s+is the product of\s+(?P<a>.+?)\s+and\s+(?P<b>.+)$", r"To find \g<term>, multiply \g<a> by \g<b>"),
        (r"^(?P<subject>.+?)\s+have both\s+(?P<a>.+?)\s+and\s+(?P<b>.+?), so they are represented as\s+(?P<c>.+)$", r"For \g<subject>, keep track of two things: \g<a> and \g<b>. They are represented as \g<c>"),
        (r"^(?P<term>.+?)\s+is the vector sum of\s+(?P<rest>.+)$", r"To find \g<term>, add \g<rest> as vectors"),
        (r"^(?P<subject>.+?)\s+points in the direction of\s+(?P<target>.+)$", r"\g<subject> points the same way as \g<target>"),
        (r"^(?P<term>.+?)\s+describes how\s+(?P<rest>.+)$", r"\g<term> explains the way \g<rest>"),
        (r"^(?P<law>.+?)\s+states that when one object exerts a force on a second object, the second object exerts a force of equal magnitude and opposite direction on the first object$", r"The two objects exert forces on each other. Those forces are equal in strength and point in opposite directions"),
        (r"^(?P<term>.+?)\s+states that\s+(?P<rest>.+)$", r"The key point in \g<term> is this: \g<rest>"),
        (r"^For the same (?P<fixed>[^,]+), a larger (?P<var>[^ ]+) produces a larger (?P<out>.+)$", r"Keep \g<fixed> fixed: increasing \g<var> also increases \g<out>"),
        (r"^For the same (?P<fixed>[^,]+), a larger (?P<var>[^ ]+) produces a smaller (?P<out>.+)$", r"Keep \g<fixed> fixed: increasing \g<var> decreases \g<out>"),
    ]
    for pattern, replacement in rules:
        changed = re.sub(pattern, replacement, s, flags=re.I)
        if changed != s:
            s = changed
            break
    # Convert a common cause/result construction into a spoken conditional.
    s = re.sub(r"\bfor This\b", "for this", s)
    s = re.sub(r"^Think of A\b", "Think of a", s)
    s = re.sub(r"^Think of An\b", "Think of an", s)
    s = re.sub(r"^Think of The\b", "Think of the", s)
    s = re.sub(r"^For ([A-Z][a-z]+), keep track", lambda m: "For " + m.group(1).lower() + ", keep track", s)
    s = re.sub(r"(To find )The\b", r"\1the", s)
    s = re.sub(r"^When the (.+?) is zero, (.+)$", r"If the \1 is zero, \2", s, flags=re.I)
    s = re.sub(r"^When the (.+?) is not zero, (.+)$", r"If the \1 is not zero, \2", s, flags=re.I)
    # Avoid a long breathless line: split at a natural conjunction and retain
    # the second clause as a separate spoken sentence.
    if len(s) > 175 and ", and " in s:
        left, right = s.split(", and ", 1)
        s = left.rstrip(" ,") + ". And " + right[0].lower() + right[1:]
    s = s[0].upper() + s[1:] if s else s
    return s + ("." if s and s[-1] not in ".!?" else "")



def _split_spoken(text: str, max_chars: int = 180) -> list[str]:
    """Split long narration into short breath-sized teacher utterances."""
    remaining = text.strip()
    parts: list[str] = []
    while len(remaining) > max_chars:
        window = remaining[:max_chars + 1]
        candidates = [window.rfind(token) for token in (", and ", "; ", ", ", " while ", " unless ", " because ")]
        cut = max(candidates)
        if cut < 65:
            cut = window.rfind(" ")
        if cut < 45:
            cut = max_chars
        head = remaining[:cut].strip(" ,;:")
        if head:
            parts.append(head.rstrip(".!?") + ".")
        remaining = remaining[cut:].lstrip(" ,;:")
        remaining = re.sub(r"^(?:and|but|so)\s+", "", remaining, flags=re.I)
    if remaining:
        remaining = remaining[0].upper() + remaining[1:] if remaining else remaining
        parts.append(remaining.rstrip(".!?") + ("." if remaining[-1] not in ".!?" else ""))
    return parts or [text]


def _explicit_relation_diagram(sentence: str, index: int) -> dict[str, Any] | None:
    for pattern in _RELATIONS:
        match = pattern.search(sentence)
        if not match:
            continue
        left, right = match.group("a").strip(" ,"), match.group("b").strip(" ,")
        if not left or not right or left.lower() == right.lower():
            continue
        return {
            "type": "diagram", "diagram_type": "explicit_relationship",
            "title": "How the ideas connect", "description": "Connector follows the relationship stated in the notes.",
            "coordinate_system": {"width": 520, "height": 210},
            "elements": [
                {"id": f"rel-{index}-left", "kind": "rounded_rectangle", "x": 22, "y": 72, "width": 180, "height": 62, "label": left[:30]},
                {"id": f"rel-{index}-arrow", "kind": "arrow", "x1": 202, "y1": 103, "x2": 315, "y2": 103},
                {"id": f"rel-{index}-right", "kind": "rounded_rectangle", "x": 315, "y": 72, "width": 180, "height": 62, "label": right[:30]},
            ],
        }
    return None

# For sample: free body diagram sketch for Newton's Laws
# Draw a generic object + direction vecotrs + labels
def _free_body_sketch(sentence: str, index: int, scene_context: str = "") -> dict[str, Any] | None:
    low = (scene_context + " " + sentence).lower()
    sentence_low = sentence.lower()
    if not ("net force" in sentence_low and "object" in sentence_low and "acceleration" in low and ("direction" in low or "force diagram" in low)):
        return None
    elements: list[dict[str, Any]] = [
        {"id": f"fbd-{index}-top", "kind": "line", "x1": 178, "y1": 76, "x2": 302, "y2": 76},
        {"id": f"fbd-{index}-right", "kind": "line", "x1": 302, "y1": 76, "x2": 302, "y2": 166},
        {"id": f"fbd-{index}-bottom", "kind": "line", "x1": 302, "y1": 166, "x2": 178, "y2": 166},
        {"id": f"fbd-{index}-left", "kind": "line", "x1": 178, "y1": 166, "x2": 178, "y2": 76},
        {"id": f"fbd-{index}-object", "kind": "text", "x": 214, "y": 126, "text": "object"},
        {"id": f"fbd-{index}-force", "kind": "arrow", "x1": 302, "y1": 121, "x2": 435, "y2": 121, "label": "F net", "label_x": 365, "label_y": 103, "stroke": "#315F45", "strokeWidth": 3},
    ]
    if "acceleration points in the direction" in low or "same direction as the net force" in low:
        elements.append({"id": f"fbd-{index}-accel", "kind": "arrow", "x1": 302, "y1": 145, "x2": 435, "y2": 145, "label": "a", "label_x": 365, "label_y": 163, "stroke": "#B56B36", "strokeWidth": 2.5})
    return {
        "type": "diagram", "diagram_type": "free_body_sketch",
        "title": "Single-object force sketch",
        "description": "Only the resultant force and direction relationship stated in the source are shown. No individual forces are assumed.",
        "coordinate_system": {"width": 520, "height": 230},
        "elements": elements,
    }



def _paired_object_diagram(sentence: str, index: int, scene_context: str = "") -> dict[str, Any] | None:
    low = (scene_context + " " + sentence).lower()
    current = sentence.lower()
    if not ("equal magnitude" in current and "opposite direction" in current and "different objects" in low):
        return None
    elements: list[dict[str, Any]] = []
    # Each object is drawn as four separate marker strokes. The arrows then
    # show only the opposite directions stated in the source, not a force type.
    for prefix, left in (("a", 70), ("b", 370)):
        elements.extend([
            {"id": f"pair-{index}-{prefix}-top", "kind": "line", "x1": left, "y1": 78, "x2": left + 105, "y2": 78},
            {"id": f"pair-{index}-{prefix}-right", "kind": "line", "x1": left + 105, "y1": 78, "x2": left + 105, "y2": 150},
            {"id": f"pair-{index}-{prefix}-bottom", "kind": "line", "x1": left + 105, "y1": 150, "x2": left, "y2": 150},
            {"id": f"pair-{index}-{prefix}-left", "kind": "line", "x1": left, "y1": 150, "x2": left, "y2": 78},
            {"id": f"pair-{index}-{prefix}-label", "kind": "text", "x": left + 45, "y": 120, "text": f"Object {prefix.upper()}"},
        ])
    elements.extend([
        {"id": f"pair-{index}-force-a", "kind": "arrow", "x1": 175, "y1": 112, "x2": 42, "y2": 112, "label": "force on A", "label_x": 32, "label_y": 94, "stroke": "#B56B36"},
        {"id": f"pair-{index}-force-b", "kind": "arrow", "x1": 370, "y1": 112, "x2": 503, "y2": 112, "label": "force on B", "label_x": 400, "label_y": 94, "stroke": "#315F45"},
    ])
    return {
        "type": "diagram", "diagram_type": "paired_object_interaction",
        "title": "Two objects, opposite forces",
        "description": "Schematic layout: the source states equal magnitude and opposite direction, and that the forces act on different objects. No particular force type is assumed.",
        "coordinate_system": {"width": 540, "height": 220}, "elements": elements,
    }



def make_teaching_steps(scene: dict[str, Any]) -> list[dict[str, Any]]:
    scene_id = str(scene.get("id", "section"))
    title = str(scene.get("title") or "Key idea").strip()

    steps: list[dict[str, Any]] = [{
        "id": f"{scene_id}-heading",
        "narration": "",
        "board": {"type": "heading", "text": title},
        "pace_ms": 180,
    }]

    explanation = str(scene.get("explanation") or "").strip()
    sentence_list = _sentences(explanation)

    fbd_added = False
    skipped_sentences: set[int] = set()

    for index, sentence in enumerate(sentence_list):
        if index in skipped_sentences:
            continue

        if re.match(
            r"^(this document|the document|your material|the source|this source)\b",
            sentence,
            re.I,
        ):
            continue

        narration = _spoken_version(sentence)

        # Preserve the existing diagram-generation rules.
        fbd = None

        if not fbd_added:
            fbd = _free_body_sketch(
                sentence, index + 1, explanation
            )

            if fbd:
                fbd_added = True

                for later_index in range(index + 1, len(sentence_list)):
                    later = sentence_list[later_index]

                    if re.search(
                        r"acceleration points in the direction of the net force|"
                        r"acceleration points the same direction as the net force",
                        later,
                        re.I,
                    ):
                        narration += " " + _spoken_version(later)
                        skipped_sentences.add(later_index)
                        break

        paired = _paired_object_diagram(
            sentence, index + 1, explanation
        )

        diagram = (
            fbd
            or paired
            or _explicit_relation_diagram(sentence, index + 1)
        )

        # Split long narration into manageable speaking sections.
        utterances = _split_spoken(narration)

        for part_index, utterance in enumerate(utterances):

            if diagram and part_index == 0:
                board = diagram

            elif part_index > 0:
                # Keep continuation text readable instead of
                # turning it into disconnected fragments.
                board = {
                    "type": "paragraph",
                    "text": utterance,
                }

            else:
                clean_sentence = sentence.strip().rstrip(".!? ")

                # Detect mathematical equations.
                equation_match = re.search(
                    r"\b[A-Za-z][A-Za-z0-9_]*\s*(?:=|≈|≠|≤|≥)\s*[^,;.!?]+",
                    clean_sentence,
                )

                if equation_match:
                    board = {
                        "type": "equation",
                        "text": equation_match.group().strip(),
                    }

                # Detect definitions.
                else:
                    definition = _DEFINITION.match(clean_sentence)

                    if (
                        definition
                        and len(definition.group("term").split()) <= 6
                    ):
                        term = definition.group("term").strip()
                        meaning = definition.group("rest").strip()

                        board = {
                            "type": "highlight",
                            "text": f"{term}: {meaning}",
                        }

                    # Detect important reminders.
                    elif re.match(
                        r"^(remember|important|note that|keep in mind)\b",
                        clean_sentence,
                        re.I,
                    ):
                        board = {
                            "type": "callout",
                            "title": "Remember",
                            "text": clean_sentence,
                        }

                    # Default: show a complete explanation.
                    else:
                        board = {
                            "type": "paragraph",
                            "text": clean_sentence,
                        }

            steps.append({
                "id": f"{scene_id}-beat-{index + 1}-{part_index + 1}",
                "narration": utterance,
                "board": board,
                "pace_ms": 160,
            })

    # Preserve source-page references.
    pages = scene.get("source_pages") or []

    if pages:
        steps.append({
            "id": f"{scene_id}-reference",
            "narration": "",
            "board": {
                "type": "source_reference",
                "pages": pages,
            },
            "pace_ms": 100,
        })

    return steps


def attach_teaching_steps(lesson: dict[str, Any]) -> dict[str, Any]:
    for scene in lesson.get("scenes", []):
        scene["teaching_steps"] = make_teaching_steps(scene)
    return lesson
