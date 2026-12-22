"""The independently movable blocks of the public homepage."""

from typing import NamedTuple


class Section(NamedTuple):
    title: str
    description: str
    template: str


HOME_SECTIONS = {
    "hero": Section(
        "Hero",
        "Chair's portrait, quote and action buttons",
        "partials/core/home_hero.html",
    ),
    "welcome": Section(
        "Welcome and mission",
        "Welcome banner, photo carousel and mission statement",
        "partials/core/home/mission.html",
    ),
    "aspirants": Section(
        "Ukweli Aspirants",
        "Registration links and leadership roles",
        "partials/core/home/aspirants.html",
    ),
    "video": Section(
        "Watch Our Movement", "Featured movement video", "partials/core/home/video.html"
    ),
    "news": Section(
        "Ukweli Newswire",
        "Lead article and more updates",
        "partials/core/home/news.html",
    ),
    "pathways": Section(
        "Explore the movement",
        "Social justice and Active citizenship cards",
        "partials/core/home/pathways.html",
    ),
}


def ordered_keys(saved: object) -> tuple[str, ...]:
    """Drop retired keys and append newly introduced sections in default order."""
    known = (
        [key for key in saved if isinstance(key, str) and key in HOME_SECTIONS]
        if isinstance(saved, list)
        else []
    )
    return tuple(dict.fromkeys([*known, *HOME_SECTIONS]))
