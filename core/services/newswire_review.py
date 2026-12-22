"""Current submissions are the review notification inbox."""

from core.models import BlogPost


def pending_news_reviews():
    return BlogPost.objects.filter(
        is_published=False, review_submitted_at__isnull=False
    )


def review_notifications():
    pending = pending_news_reviews()
    return {
        "count": pending.count(),
        "articles": list(
            pending.order_by("-review_submitted_at", "-pk").values(
                "pk", "title", "review_submitted_at"
            )[:5]
        ),
    }
