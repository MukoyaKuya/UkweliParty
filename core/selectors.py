"""Read models for public content. Keep querysets lazy until rendering."""

from .models import BlogPost, CarouselImage, FloatingImage, HomeVideo


def homepage_content() -> dict[str, object]:
    latest_posts = (
        BlogPost.objects.filter(is_published=True)
        .order_by("-is_featured", "-created_at", "-pk")
        .only(
            "id",
            "title",
            "slug",
            "excerpt",
            "image",
            "cropping",
            "created_at",
            "category",
        )[:4]
    )
    video = (
        HomeVideo.objects.filter(is_active=True)
        .order_by("-created_at")
        .only(
            "title",
            "description",
            "video_url",
            "video_file",
            "thumbnail",
            "button_text",
            "button_url",
        )
        .first()
    )
    carousel_images = (
        CarouselImage.objects.filter(is_active=True)
        .order_by("order", "-created_at")
        .only("id", "title", "image", "cropping")
    )
    floating_image = (
        FloatingImage.objects.filter(is_active=True, position="hero_right")
        .only("id", "name", "image")
        .first()
    )

    return {
        "latest_posts": latest_posts,
        "party_video": video,
        "carousel_images": carousel_images,
        "floating_image": floating_image,
    }
