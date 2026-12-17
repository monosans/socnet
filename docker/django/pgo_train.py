#!/usr/bin/env python3
"""Run socnet_rs over Markdown, so that an instrumented build records which code is hot."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from socnet_rs import markdownify, normalize_str


def main() -> None:
    markdown_dir, po_file = map(Path, sys.argv[1:])
    texts = [path.read_text("utf-8") for path in sorted(markdown_dir.rglob("*.md"))]
    if not texts:
        sys.exit(f"No Markdown files in {markdown_dir}")
    # Short Russian texts, like most messages and comments.
    texts += re.findall(r'^msgstr "(.+)"$', po_file.read_text("utf-8"), re.MULTILINE)
    for text in texts:
        # Messages and comments are about a paragraph long, posts about a page.
        for part in (text, *text.split("\n\n")):
            normalize_str(part)
            markdownify(part)


if __name__ == "__main__":
    main()
