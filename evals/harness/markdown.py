from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token


_MARKDOWN = MarkdownIt("commonmark").enable(["table", "strikethrough"])


def read_markdown(source: Path) -> list[Token]:
    text = source.read_text(encoding="utf-8")
    if source.name == "SKILL.md" and text.startswith("---\n"):
        _, separator, body = text[4:].partition("\n---\n")
        if separator:
            text = body
    return _MARKDOWN.parse(text)


def inline_text(token: Token) -> str:
    return "".join(
        child.content for child in token.children or () if child.type in ("text", "code_inline")
    )


def headings(tokens: list[Token]) -> Iterator[tuple[int, int, str]]:
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            yield index, int(token.tag[1:]), inline_text(tokens[index + 1])


def heading_anchors(tokens: list[Token]) -> set[str]:
    anchors: set[str] = set()
    for _, _, title in headings(tokens):
        base = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        slug = base
        suffix = 1
        while slug in anchors:
            slug = f"{base}-{suffix}"
            suffix += 1
        anchors.add(slug)
    return anchors


def local_links(source: Path, tokens: Iterable[Token]) -> Iterator[tuple[Path, str]]:
    for token in tokens:
        for child in token.children or ():
            if child.type == "link_open":
                href = child.attrGet("href")
            elif child.type == "image":
                href = child.attrGet("src")
            else:
                continue
            if not isinstance(href, str):
                continue
            url = urlsplit(href)
            if url.netloc or url.scheme:
                continue
            target = source.parent / unquote(url.path) if url.path else source
            yield target.resolve(), unquote(url.fragment)
