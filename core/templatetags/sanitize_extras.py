import re

import bleach
from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe


register = template.Library()

ALLOWED_TAGS = [
    'a', 'abbr', 'b', 'blockquote', 'br', 'code', 'div', 'em', 'h1', 'h2', 'h3',
    'h4', 'h5', 'h6', 'hr', 'i', 'li', 'ol', 'p', 'pre', 'span', 'strong',
    'table', 'tbody', 'td', 'th', 'thead', 'tr', 'ul',
]

ALLOWED_ATTRIBUTES = {
    '*': ['class'],
    'a': ['href', 'rel', 'target', 'title'],
    'abbr': ['title'],
    'td': ['colspan', 'rowspan'],
    'th': ['colspan', 'rowspan', 'scope'],
}

ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']

_HTML_BLOCK_RE = re.compile(r'<\s*(p|h[1-6]|ul|ol|div|blockquote|table)\b', re.IGNORECASE)
_SOURCES_LIST_RE = re.compile(
    r'(<h[1-6]\b[^>]*>\s*Sources(?:\s*&amp;?\s*References)?\s*</h[1-6]>\s*)<ul\b',
    re.IGNORECASE,
)


@register.filter
def sanitize_html(value):
    cleaned = bleach.clean(
        value or '',
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    )
    return mark_safe(cleaned)


def _is_subheading(line):
    """Short standalone lines without terminal punctuation become subheadings."""
    if len(line) > 80 or len(line.split()) > 12:
        return False
    return not line.endswith(('.', ',', ';', ':', '!', '”', '"'))


@register.filter
def article_body(value, title=None):
    """Render article content as proper paragraphs and subheadings.

    - Rich HTML content (e.g. from CKEditor) is sanitized and rendered as-is.
    - Plain text: each non-empty line becomes its own <p>; short title-like
      lines become <h3 class="article-subheading">. Text is HTML-escaped.
    """
    if not value:
        return ''
    text = str(value)
    if _HTML_BLOCK_RE.search(text):
        cleaned = str(sanitize_html(text))
        cleaned = _SOURCES_LIST_RE.sub(r'\1<ul class="manifesto-sources-list"', cleaned, count=1)
        return mark_safe(cleaned)

    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if title:
        first, _, rest = text.lstrip().partition('\n')
        if first.lstrip('#').strip().casefold() == title.strip().casefold():
            text = rest
    parts = []
    for raw in text.split('\n'):
        line = raw.strip()
        if not line:
            continue
        heading = re.match(r'^#{1,6}\s+(.+)', line) if title else None
        if heading or _is_subheading(line):
            parts.append(f'<h3 class="article-subheading">{escape(heading[1] if heading else line)}</h3>')
        else:
            parts.append(f'<p>{escape(line)}</p>')
    return mark_safe('\n'.join(parts))



@register.filter
def evidence_flag_code(evidence):
    """Render emoji flags consistently on systems without flag glyphs."""
    flag = evidence.flag_emoji
    if len(flag) == 2 and all(0x1F1E6 <= ord(char) <= 0x1F1FF for char in flag):
        return "".join(chr(ord(char) - 0x1F1E6 + ord("a")) for char in flag)
    country = evidence.country.split("(", 1)[0].strip().casefold()
    return {
        "botswana": "bw", "singapore": "sg", "kenya": "ke", "rwanda": "rw",
        "finland": "fi", "south africa": "za", "brazil": "br", "india": "in",
    }.get(country, "")
