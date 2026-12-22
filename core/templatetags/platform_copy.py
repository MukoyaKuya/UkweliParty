from base64 import urlsafe_b64decode

from django import template
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


class PlatformText(template.Node):
    def __init__(self, key, default):
        self.key = key
        self.default = default

    def render(self, context):
        settings = context.get("site_settings")
        override = settings.copy_overrides.get(self.key) if settings else None
        if override is None:
            return mark_safe(self.default)
        return escape(override)


@register.tag
def platform_text(parser, token):
    _, key, default = token.split_contents()
    return PlatformText(key, urlsafe_b64decode(default).decode())



@register.filter
def mission_statement(value):
    phrase = "pro-people social, political, and economic system"
    before, found, after = value.partition(phrase)
    if not found:
        return escape(value)
    return format_html('{}<span class="ukweli-mission-highlight">{}</span>{}',
                       escape(before), phrase, escape(after))
