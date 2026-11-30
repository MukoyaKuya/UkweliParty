"""
Public page views: home, about, manifesto, gallery, blog, resources, events, etc.
County, legal, and tribe views are in separate modules.
"""
import random
import string

from django.core.cache import cache
from django.db.models import F
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django_ratelimit.decorators import ratelimit
from core.utils.request import ratelimit_client_ip
from ..cache_utils import cache_page_unless_debug

from ..models import (
    Leader, ManifestoItem, ManifestoEvidence, BlogPost, County, PageContent,
    HomeVideo, GatePass, CarouselImage, FloatingImage,
    GalleryPost, Event, Resource,
)

from users.models import Member


@cache_page_unless_debug(60 * 15)
def home(request):
    stats = cache.get('home:stats:v1')
    if not stats:
        stats = {
            'member_count': Member.objects.count(),
            'total_counties': County.objects.count(),
            'active_counties': County.objects.filter(presence_status='active').count(),
            'growing_counties': County.objects.filter(presence_status='growing').count(),
        }
        cache.set('home:stats:v1', stats, 300)

    featured_posts = (
        BlogPost.objects.filter(is_published=True, is_featured=True)
        .only('id', 'title', 'slug', 'excerpt', 'image', 'cropping', 'created_at', 'category')[:3]
    )
    latest_posts = (
        BlogPost.objects.filter(is_published=True)
        .only('id', 'title', 'slug', 'excerpt', 'image', 'cropping', 'created_at', 'category')[:3]
    )
    video = HomeVideo.objects.filter(is_active=True).order_by('-created_at').only('title', 'description', 'video_url', 'video_file', 'thumbnail', 'button_text', 'button_url').first()
    carousel_images = CarouselImage.objects.filter(is_active=True).order_by('order', '-created_at').only('id', 'title', 'image', 'cropping')
    floating_image = FloatingImage.objects.filter(is_active=True, position='hero_right').only('id', 'name', 'image').first()

    context = {
        'featured_posts': featured_posts,
        'latest_posts': latest_posts,
        'video': video,
        'party_video': video,
        'carousel_images': carousel_images,
        'floating_image': floating_image,
        **stats
    }
    return render(request, 'core/home.html', context)


@cache_page_unless_debug(60 * 15)
def about(request):
    leaders = Leader.objects.all()
    try:
        page_content = PageContent.objects.get(page_name='about')
        member_count = page_content.kpi_value if page_content.kpi_value is not None else Member.objects.count()
    except PageContent.DoesNotExist:
        page_content = None
        member_count = Member.objects.count()

    total_counties = County.objects.count()
    active_counties = County.objects.filter(presence_status='active').count()

    return render(request, 'core/about.html', {
        'leaders': leaders,
        'member_count': member_count,
        'total_counties': total_counties,
        'active_counties': active_counties,
        'page_content': page_content,
    })


@cache_page_unless_debug(60 * 60)
def manifesto(request):
    items = ManifestoItem.objects.all()
    return render(request, 'core/manifesto.html', {'items': items})


def manifesto_detail(request, slug):
    item = get_object_or_404(ManifestoItem, slug=slug)
    return render(request, 'core/manifesto_detail.html', {'item': item})


@cache_page_unless_debug(60 * 20)
def gallery(request):
    posts = GalleryPost.objects.prefetch_related('images').all()
    return render(request, 'core/gallery.html', {'posts': posts})


def leader_detail(request, slug):
    leader = get_object_or_404(Leader, slug=slug)
    return render(request, 'core/leader_detail.html', {'leader': leader})


def manifesto_list(request):
    commandments = list(ManifestoItem.objects.order_by('order').values_list('title', flat=True))
    # Fallback to hardcoded list if database is empty 
    if not commandments:
        commandments = [
            "Legalize Marijuana for Export",
            "Rearing Snakes for Venom Export",
            "Exporting Hyena Meat",
            "Hang the Corrupt",
            "Shut Down SGR",
            "4-Day Work Week",
            "Suspend the Constitution",
            "Move Capital to Isiolo",
            "Create 8 States",
            "Deport Idle Foreigners"
        ]
    return render(request, 'partials/manifesto_list.html', {'commandments': commandments})


def events(request):
    upcoming_events = Event.objects.filter(date__gte=timezone.now()).order_by('date')
    past_events = Event.objects.filter(date__lt=timezone.now()).order_by('-date')
    return render(request, 'core/events.html', {'upcoming_events': upcoming_events, 'past_events': past_events})


@ratelimit(key=ratelimit_client_ip, rate='5/m', block=True)
def download_gate_pass(request, uuid):
    event = get_object_or_404(Event, uuid=uuid)
    
    # Check if there's a recent gate pass with a PDF for this event
    # (Just an example of how we might reuse, but original logic was new for each)
    # Let's stick to the refactored logic but check if the specific gate_pass we just created has it (unlikely)
    # or just proceed. 
    
    # Actually, the original view created a NEW GatePass every time.
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
    gate_pass = GatePass.objects.create(event=event, code=code)
    
    # Trigger the task
    from core.tasks import generate_gate_pass_task
    generate_gate_pass_task.delay(gate_pass.id)
    
    return render(request, 'core/gate_pass_processing.html', {
        'event': event,
        'gate_pass': gate_pass
    })

def check_gate_pass_status(request, gate_pass_uuid):
    gate_pass = get_object_or_404(GatePass, uuid=gate_pass_uuid)
    if gate_pass.pdf_file:
        return render(request, 'core/partials/gate_pass_ready.html', {'gate_pass': gate_pass})
    return render(request, 'core/partials/gate_pass_status.html', {
        'gate_pass': gate_pass,
        'status': 'processing'
    })




def resources(request):
    docs = Resource.objects.filter(is_public=True)
    return render(request, 'core/resources.html', {'docs': docs})


def cannabis_country_detail(request, country_slug):
    evidence = get_object_or_404(ManifestoEvidence, item__slug='marijuana', slug=country_slug)
    other_countries = ManifestoEvidence.objects.filter(item__slug='marijuana').exclude(slug=country_slug)[:6]
    return render(request, 'core/cannabis_country_detail.html', {
        'evidence': evidence,
        'other_countries': other_countries
    })


@cache_page_unless_debug(60 * 10)
def blog_list(request):
    category = request.GET.get('category')
    posts = BlogPost.objects.filter(is_published=True)
    if category:
        posts = posts.filter(category=category)
    categories = BlogPost.CATEGORY_CHOICES
    return render(request, 'core/blog_list.html', {
        'posts': posts,
        'categories': categories,
        'current_category': category,
    })


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    BlogPost.objects.filter(pk=post.pk).update(views=F('views') + 1)
    related_posts = BlogPost.objects.filter(is_published=True, category=post.category).exclude(id=post.id)[:3]
    return render(request, 'core/blog_detail.html', {
        'post': post,
        'related_posts': related_posts,
    })
