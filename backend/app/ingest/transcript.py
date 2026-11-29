"""Parse meeting notes and interview transcripts into Evidence, one per speaker turn.

Plain code, no AI. A turn is the unit a PRD can cite later: "M01-T014" means
turn 14 of the first meeting/interview file.

Supported shapes:
  Maya: I couldn't find a slot.       (.txt / .md, "Speaker: text")
  **Maya:** I couldn't find a slot.   (markdown bold labels)
  <v Maya>I couldn't find a slot.     (.vtt voice tags)
  Lines with no speaker label         (one turn per paragraph)
"""

import re

from app.schemas import Evidence, SourceType

# "Name:" at the start of a line. We cap the label at 4 short words so a normal
# sentence like "Note that the bug is: ..." isn't mistaken for a speaker.
_LABEL = re.compile(r"^\**(?P<who>[^\s:*<>][^:*<>]{0,38}?)\**\s*:\**\s+(?P<text>.*)$")
_VTT_VOICE = re.compile(r"^<v\s+(?P<who>[^>]+)>(?P<text>.*?)(</v>)?$")
_VTT_TIME = re.compile(r"^\d{0,2}:?\d{2}:\d{2}[.,]\d{3}\s+-->")
_TAGS = re.compile(r"</?[a-z][^>]*>")


def _label(line: str) -> tuple[str, str] | None:
    m = _VTT_VOICE.match(line)
    if m:
        return m["who"].strip(), m["text"].strip()
    m = _LABEL.match(line)
    if m and len(m["who"].split()) <= 4:
        return m["who"].strip(), m["text"].strip()
    return None


def _vtt_lines(raw: str) -> list[str]:
    """Drop the WEBVTT header, cue numbers, timestamps and NOTE blocks.

    A blank line is kept between cues so each cue stays its own paragraph.
    """
    out: list[str] = []
    for block in re.split(r"\n\s*\n", raw.replace("\r\n", "\n")):
        lines = block.strip().splitlines()
        if not lines or lines[0].startswith(("WEBVTT", "NOTE", "STYLE")):
            continue
        # a cue is: optional id line, a timestamp line, then the text
        while lines and not _VTT_TIME.match(lines[0]) and len(lines) > 1:
            lines.pop(0)
        if lines and _VTT_TIME.match(lines[0]):
            lines.pop(0)
        text = [ln for ln in lines if ln.strip()]
        if text:
            out.extend(text)
            out.append("")
    return out


def parse_transcript(
    raw: str,
    *,
    file_index: int,
    filename: str,
    source_type: SourceType = SourceType.transcript,
) -> list[Evidence]:
    if filename.lower().endswith(".vtt"):
        lines = _vtt_lines(raw)
    else:
        lines = raw.replace("\r\n", "\n").splitlines()

    # Each turn is [speaker | None, [text lines]]. A blank line ends a turn.
    turns: list[list] = []
    current: list | None = None
    for line in lines:
        line = line.strip()
        if not line:
            current = None
            continue
        found = _label(line)
        if found:
            current = [found[0], [found[1]]]
            turns.append(current)
        elif current is not None:
            current[1].append(line)  # wrapped continuation of the same turn
        else:
            current = [None, [line]]  # unlabelled paragraph: its own turn
            turns.append(current)

    evidence: list[Evidence] = []
    for speaker, parts in turns:
        text = _TAGS.sub("", " ".join(p for p in parts if p)).strip()
        if not text:
            continue
        meta = {"source": filename}
        if speaker:
            meta["speaker"] = speaker
        evidence.append(
            Evidence(
                # numbered after empty turns are dropped, so IDs have no gaps
                id=f"M{file_index:02d}-T{len(evidence) + 1:03d}",
                source_type=source_type,
                text=text,
                metadata=meta,
            )
        )
    return evidence
