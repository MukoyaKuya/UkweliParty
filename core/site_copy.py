"""Discover and compile editable plain text from first-party HTML templates."""

import re
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.template.base import DebugLexer, TokenType

# Leave code, whitespace-sensitive content and form values alone.
SKIPPED_TAGS = {"script", "style", "pre", "code", "svg"}
TEXT_ATTRIBUTES = {"alt", "title", "placeholder", "aria-label", "aria-description"}
ATTRIBUTE = re.compile(r"""([^\s=/<>"']+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?""")
MARKER = "\x00"


@dataclass(frozen=True)
class CopyEntry:
    key: str
    template: str
    default: str


def public_template_name(path):
    path = Path(path)
    if path.suffix != ".html":
        return None
    for root in template_roots():
        if path.is_relative_to(root):
            relative = path.relative_to(root)
            if relative.parts[0] not in {"admin", "admin_backup", "registration"}:
                return relative.as_posix()
    return None


def template_roots():
    return (
        settings.BASE_DIR / "templates",
        *(Path(app.path) / "templates" for app in apps.get_app_configs()
          if Path(app.path).is_relative_to(settings.BASE_DIR)
          and Path(app.path).parent == settings.BASE_DIR),
    )


class CopyScanner(HTMLParser):
    def __init__(self, masked):
        super().__init__(convert_charrefs=False)
        self.line_starts = [0, *(m.end() for m in re.finditer("\n", masked))]
        self.spans = []
        self.pending = None
        self.skipped = None
        self.feed(masked)
        self.close()
        self.flush()

    def source_offset(self):
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def flush(self):
        if self.pending:
            self.spans.append(self.pending)
            self.pending = None

    def handle_data(self, data):
        if self.skipped is not None:
            return
        start = self.source_offset()
        if self.pending and self.pending[1] == start:
            self.pending = (self.pending[0], start + len(data))
        else:
            self.flush()
            self.pending = (start, start + len(data))

    def handle_entityref(self, name):
        self.handle_data("&" + name + ";")

    def handle_charref(self, name):
        self.handle_data("&#" + name + ";")

    def handle_starttag(self, tag, attrs):
        self.flush()
        if self.skipped:
            return
        if tag in SKIPPED_TAGS:
            self.skipped = tag
            return
        raw = self.get_starttag_text()
        for match in ATTRIBUTE.finditer(raw, len(tag) + 1):
            if match[1].lower() not in TEXT_ATTRIBUTES:
                continue
            for group in (2, 3):
                if match[group] is not None and MARKER not in match[group]:
                    start, stop = match.span(group)
                    self.spans.append((self.source_offset() + start, self.source_offset() + stop))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        self.flush()
        if tag == self.skipped:
            self.skipped = None

    def handle_comment(self, data):
        self.flush()


def copy_spans(source, template):
    """Yield editable ranges and stable keys for this template."""
    masked = list(source)
    literal = False
    for token in DebugLexer(source).tokenize():
        directive = token.contents.split(None, 1)[0] if token.token_type == TokenType.BLOCK and token.contents else ""
        if directive in {"comment", "verbatim"}:
            literal = True
        if token.token_type != TokenType.TEXT or literal:
            start, stop = token.position
            masked[start:stop] = [char if char == "\n" else MARKER for char in source[start:stop]]
        if directive in {"endcomment", "endverbatim"}:
            literal = False
    masked_source = "".join(masked)
    for start, stop in CopyScanner(masked_source).spans:
        for segment in re.finditer(r"[^\x00]+", masked_source[start:stop]):
            raw = segment.group()
            text = raw.strip()
            default = unescape(text)
            if not any(char.isalpha() for char in default):
                continue
            begin = start + segment.start() + len(raw) - len(raw.lstrip())
            # Preserve saved copy overrides when the pathway cards move out of Newswire.
            key_template = "partials/core/home/news.html" if template == "partials/core/home/pathways.html" else template
            key = sha256(f"{key_template}\0{default}".encode()).hexdigest()
            yield begin, begin + len(text), CopyEntry(key, template, default)


@lru_cache(maxsize=1)
def copy_catalog():
    entries = {}
    for root in template_roots():
        for path in sorted(root.rglob("*.html")):
            name = public_template_name(path)
            if name:
                for _, _, entry in copy_spans(path.read_text(encoding="utf-8"), name):
                    entries.setdefault(entry.key, entry)
    return entries
