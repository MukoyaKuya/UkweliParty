"""Render the authored briefs and update the selected manifesto records."""

from django.db import transaction
from django.utils.html import format_html, format_html_join

from core.cache_utils import invalidate_home_cache
from core.content.manifesto_briefs import BRIEFS
from core.models import ManifestoEvidence, ManifestoItem


def render_brief(brief):
    sections = format_html_join(
        "\n", '<h3 class="article-subheading">{}</h3><p>{}</p>', brief["sections"]
    )
    sources = format_html_join(
        "\n", '<li><a href="{}">{}</a></li>',
        ((url, label) for label, url in brief["sources"]),
    )
    return format_html(
        '<p>{}</p>{}<h3 class="article-subheading">Sources</h3><ul>{}</ul>',
        brief["intro"], sections, sources,
    )


@transaction.atomic
def update_briefs(slugs, *, replace=True):
    updated = []
    for slug in slugs:
        item = ManifestoItem.objects.select_for_update().filter(slug=slug).first()
        if item is None:
            continue
        brief = BRIEFS[slug]
        ManifestoItem.objects.filter(pk=item.pk).update(description=render_brief(brief))
        for country, code, description in brief["evidence"]:
            flag = "".join(chr(0x1F1E6 + ord(letter) - ord("a")) for letter in code)
            evidence = item.evidence.filter(country=country).order_by("pk").first()
            if evidence is None:
                ManifestoEvidence.objects.create(
                    item=item, country=country, flag_emoji=flag, description=description,
                )
            elif replace:
                ManifestoEvidence.objects.filter(pk=evidence.pk).update(
                    flag_emoji=flag, description=description,
                )
        updated.append(slug)
    if updated:
        transaction.on_commit(invalidate_home_cache, robust=True)
    return updated
