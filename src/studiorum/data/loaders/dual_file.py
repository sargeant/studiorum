"""Merge an adventure's or book's metadata with the text from its content file.

``adventures.json`` and ``books.json`` hold each adventure's and book's
metadata and table of contents; ``adventure/adventure-<id>.json`` and
``book/book-<id>.json`` hold the sections. These functions combine the two.
"""

from __future__ import annotations

from typing import Any

from studiorum.data.models.content import ContentType

# Text sits under these in 5etools' content files (since v2.37.0) and in homebrew
TEXT_PROPS = {"adventureData": ContentType.ADVENTURE, "bookData": ContentType.BOOK}
_BOOK_KEYS = ("published", "group", "isbn", "image", "tags")


def content_text(
    data: dict[str, Any], content_type: ContentType, content_id: str | None = None
) -> dict[str, Any]:
    """A content file's ``{"data": [...]}``, taken out of its prop if it has one.

    With an id, the text with that id; without, the first.
    """
    for prop, text_type in TEXT_PROPS.items():
        if text_type is not content_type or prop not in data:
            continue
        for text in data[prop]:
            if content_id is None or str(text.get("id")).lower() == content_id.lower():
                return dict(text)
        return {}
    return data


def merge_metadata_content(
    metadata: dict[str, Any], content: dict[str, Any] | None
) -> dict[str, Any]:
    """The metadata with its ``contents`` filled from ``content["data"]``."""
    sections = (content or {}).get("data")
    if not isinstance(sections, list):
        return _metadata_only(metadata)
    contents = _chapters(metadata, sections)
    if _is_book(metadata):
        book: dict[str, Any] = {
            "name": metadata.get("name", "Unknown Book"),
            "source": metadata.get("source", "Unknown"),
            "id": metadata.get("id", "unknown"),
        }
        book.update({k: metadata[k] for k in _BOOK_KEYS if k in metadata})
        return {**book, "contents": contents}
    return {**metadata, "contents": contents}


def _chapters(metadata: dict[str, Any], sections: list[Any]) -> list[dict[str, Any]]:
    """Each table of contents entry with its section's entries and id.

    5etools pairs contents[i] with data[i]; when the counts differ the text's
    own names are used.
    """
    chapters = [c for c in metadata.get("contents", []) if isinstance(c, dict)]
    if len(chapters) != len(sections):
        chapters = [{} for _ in sections]
    merged_contents = []
    for chapter, section in zip(chapters, sections, strict=True):
        if not isinstance(section, dict):
            continue
        merged = dict(chapter)
        merged.setdefault("name", section.get("name", "Unnamed Chapter"))
        merged["entries"] = (
            section.get("entries", [])
            if section.get("type") == "section"
            else [section]
        )
        if "id" in section:
            merged["id"] = section["id"]
        merged_contents.append(merged)
    return merged_contents


def _metadata_only(metadata: dict[str, Any]) -> dict[str, Any]:
    contents = [
        {**chapter, "entries": []}
        for chapter in metadata.get("contents", [])
        if isinstance(chapter, dict)
    ]
    return {**metadata, "contents": contents}


def _is_book(metadata: dict[str, Any]) -> bool:
    """Adventures have a level or storyline; books have an author and contents."""
    if "level" in metadata or "storyline" in metadata:
        return False
    return bool(metadata.get("contents")) and "author" in metadata
