"""News listing and article HTTP handlers."""

from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from core.cache_utils import cache_page_unless_debug
from core.models import BlogPost


@cache_page_unless_debug(60 * 10)
def blog_list(request: HttpRequest) -> HttpResponse:
    category = request.GET.get("category")
    query = request.GET.get("q", "").strip()[:100]
    posts = BlogPost.objects.filter(is_published=True)
    if category:
        posts = posts.filter(category=category)
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(excerpt__icontains=query))
    categories = BlogPost.CATEGORY_CHOICES
    return render(
        request,
        "core/blog_list.html",
        {
            "query": query,
            "posts": Paginator(posts.order_by("-created_at", "-pk"), 12).get_page(
                request.GET.get("page")
            ),
            "categories": categories,
            "current_category": category,
        },
    )


def blog_detail(request: HttpRequest, slug: str) -> HttpResponse:
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    BlogPost.objects.filter(pk=post.pk).update(views=F("views") + 1)
    related_posts = BlogPost.objects.filter(
        is_published=True, category=post.category
    ).exclude(id=post.id)[:3]
    return render(
        request,
        "core/blog_detail.html",
        {
            "post": post,
            "related_posts": related_posts,
        },
    )
