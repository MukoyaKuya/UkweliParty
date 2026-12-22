"""Compile public template copy into escaped runtime lookups."""

from base64 import urlsafe_b64encode

from django.template.loaders.cached import Loader as CachedLoader

from .site_copy import copy_spans, public_template_name


class Loader(CachedLoader):
    def get_contents(self, origin):
        source = super().get_contents(origin)
        name = public_template_name(origin.name)
        if not name:
            return source
        parts = []
        offset = 0
        for start, stop, entry in sorted(copy_spans(source, name)):
            default = urlsafe_b64encode(source[start:stop].encode()).decode("ascii")
            parts.extend((source[offset:start], f"{{% platform_text {entry.key} {default} %}}"))
            offset = stop
        parts.append(source[offset:])
        return "".join(parts)
