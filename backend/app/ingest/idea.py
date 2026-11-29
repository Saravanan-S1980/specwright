"""A short free-text idea becomes a single Evidence item, ID I01, I02, ..."""

from app.schemas import Evidence, SourceType


def parse_idea(raw: str, *, file_index: int = 1, filename: str = "idea") -> list[Evidence]:
    text = " ".join(raw.split())  # collapse newlines and runs of spaces
    if not text:
        return []
    return [
        Evidence(
            id=f"I{file_index:02d}",
            source_type=SourceType.idea,
            text=text,
            metadata={"source": filename},
        )
    ]
