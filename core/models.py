import uuid
from django.conf import settings
from django.db import models
from core.storage import private_document_storage
from django.utils import timezone
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field
from image_cropping import ImageRatioField
from .models_splash import Splash
from .models_monitoring import ErrorEvent, ErrorIssue

class Leader(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, help_text="URL friendly name, e.g. alex-kamau", blank=True)
    role = models.CharField(max_length=100, help_text="e.g. Party Leader, Deputy Party Leader")
    nickname = models.CharField(max_length=100, blank=True, help_text="e.g. The Fifth")
    image = models.ImageField(upload_to='leaders/')
    bio = models.TextField(blank=True, help_text="Detailed biography.")
    twitter_handle = models.CharField(max_length=100, blank=True, help_text="@username")
    order = models.IntegerField(default=0, help_text="Higher number = earlier in list")
    
    class Meta:
        ordering = ['-order']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class LeaderImage(models.Model):
    leader = models.ForeignKey(Leader, related_name='gallery', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='leaders/gallery/')
    caption = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"Image for {self.leader.name}"

class ManifestoItem(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, help_text="URL friendly name, e.g. legalize-marijuana")
    icon = models.CharField(max_length=10, help_text="Emoji icon, e.g. 🌿")
    summary = models.TextField(help_text="Short description for the main list.")
    description = models.TextField(help_text="Detailed description for the detail page.")
    local_impact = models.TextField(help_text="Impact on Kenya.", blank=True)
    target_revenue = models.CharField(max_length=200, blank=True, help_text="Optional revenue text highlight")
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def __str__(self):
        return self.title

class ManifestoEvidence(models.Model):
    item = models.ForeignKey(ManifestoItem, on_delete=models.CASCADE, related_name='evidence')
    country = models.CharField(max_length=100)
    slug = models.SlugField(blank=True, help_text="URL-friendly country name")
    flag_emoji = models.CharField(max_length=10, blank=True, help_text="Country flag emoji")
    description = models.TextField()
    detailed_history = models.TextField(blank=True, help_text="Comprehensive legalization history")
    timeline = models.JSONField(blank=True, default=dict, help_text="Key dates and milestones")
    economic_impact = models.TextField(blank=True, help_text="Economic effects and statistics")
    lessons_for_kenya = models.TextField(blank=True, help_text="What Kenya can learn")
    annual_revenue = models.CharField(max_length=100, blank=True, help_text="Annual cannabis revenue in Ksh")

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.country)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.country} - {self.item.title}"

class GalleryPost(models.Model):
    title = models.CharField(max_length=200)
    caption = models.TextField(blank=True, help_text="Up to 500 words.")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

class PostImage(models.Model):
    post = models.ForeignKey(GalleryPost, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='gallery/')
    
    def __str__(self):
        return f"Image for {self.post.title}"

class Event(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    location = models.CharField(max_length=200)
    date = models.DateTimeField(db_index=True)
    image = models.ImageField(upload_to='events/', blank=True, null=True)
    description = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    gate_pass_downloads = models.PositiveIntegerField(default=0, help_text="Number of times the gate pass has been downloaded")
    
    class Meta:
        ordering = ['-date']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
        
    def __str__(self):
        return f"{self.title} - {self.location}"

    @property
    def is_upcoming(self):
        return self.date > timezone.now()

class GatePass(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='passes')
    code = models.CharField(max_length=20, unique=True)
    pdf_file = models.FileField(upload_to='gate_passes/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.code} - {self.event.title}"


class Resource(models.Model):
    CATEGORY_CHOICES = [
        ('party_docs', 'Official Party Documents'),
        ('financial', 'Financial Reports'),
        ('aspirants', 'Aspirant Resources'),
        ('campaign', 'Campaign & Support Materials'),
        ('branding', 'Party Branding'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, help_text="Brief description of the document")
    file = models.FileField(upload_to='resources/')
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='other',
        help_text='Choose the public folder where this file should appear. Use Other for meeting agendas, event programmes, blank forms, press kits, or general reference files.',
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_public = models.BooleanField(default=True)
    
    def get_file_type(self):
        ext = self.file.name.split('.')[-1].lower()
        if ext in ['pdf']: return 'PDF'
        if ext in ['doc', 'docx']: return 'DOC'
        if ext in ['png', 'jpg', 'jpeg']: return 'IMG'
        return 'FILE'

    def __str__(self):
        return self.title
        
    class Meta:
        ordering = ['-uploaded_at']


class ContactMessage(models.Model):
    """Model for storing contact form submissions"""
    SUBJECT_CHOICES = [
        ('membership', 'Membership Inquiry'),
        ('donation', 'Donation Question'),
        ('media', 'Media / Press'),
        ('volunteering', 'Volunteering'),
        ('policy', 'Policy Feedback'),
        ('complaint', 'Complaint'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=50, choices=SUBJECT_CHOICES)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Message'
        verbose_name_plural = 'Contact Messages'
    
    def __str__(self):
        return f"{self.name} - {self.get_subject_display()} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"


class PageContent(models.Model):
    """Model for editable page content (e.g. Counties page intro)"""
    page_name = models.CharField(max_length=50, unique=True, help_text="Internal ID e.g. 'counties', 'about'")
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    content = models.TextField(blank=True, help_text="Main content area")
    description = models.TextField(blank=True, help_text="Secondary content area or detailed description")
    image = models.ImageField(upload_to='pages/', blank=True, null=True)
    kpi_value = models.IntegerField(blank=True, null=True, help_text="Optional override for main stat (e.g. Member Count)")
    
    def __str__(self):
        return self.page_name
    
    class Meta:
        verbose_name = 'Page Content'
        verbose_name_plural = 'Page Contents'


class BlogPost(models.Model):
    """Model for news and blog posts"""
    CATEGORY_CHOICES = [
        ('news', 'Party News'),
        ('press', 'Press Release'),
        ('campaign', 'Campaign Update'),
        ('policy', 'Policy Announcement'),
        ('event', 'Event Recap'),
        ('opinion', 'Opinion'),
    ]
    
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='news', db_index=True)
    excerpt = models.TextField(max_length=300, help_text="Short summary for list views")
    content = models.TextField(help_text="Full article content (supports markdown)")
    image = models.ImageField(upload_to='blog/', blank=True, null=True)
    
    # Image Cropping - allows admin to crop the uploaded image
    from image_cropping import ImageRatioField
    cropping = ImageRatioField('image', '800x450', free_crop=True, help_text="Crop for optimal display (default 16:9, but flexible)")
    video_url = models.URLField(blank=True, null=True, help_text="YouTube or Vimeo URL")
    video_file = models.FileField(upload_to='blog/videos/', blank=True, null=True, help_text="Upload video file (MP4, etc.)")
    author = models.CharField(max_length=100, default="Ukweli Party Media")
    is_featured = models.BooleanField(default=False, help_text="Show on homepage", db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)
    review_submitted_at = models.DateTimeField(null=True, blank=True, editable=False)
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Blog Post'
        verbose_name_plural = 'Blog Posts'
        indexes = [
            models.Index(fields=['is_published', 'created_at']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:self._meta.get_field("slug").max_length].rstrip("-")
        super().save(*args, **kwargs)
        from .cache_utils import invalidate_home_cache, invalidate_content_cache
        invalidate_home_cache()
        invalidate_content_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        from .cache_utils import invalidate_home_cache, invalidate_content_cache
        invalidate_home_cache()
        invalidate_content_cache()
        
    def get_embed_url(self):
        """Convert standard YouTube URLs to embed URLs"""
        if not self.video_url:
            return None
        if 'youtube.com/watch?v=' in self.video_url:
            return self.video_url.replace('youtube.com/watch?v=', 'youtube.com/embed/')
        if 'youtu.be/' in self.video_url:
            return self.video_url.replace('youtu.be/', 'youtube.com/embed/')
        return self.video_url
        
    def __str__(self):
        return self.title
    
    @property
    def read_time(self):
        """Estimate read time based on word count"""
        word_count = len(self.content.split())
        minutes = max(1, word_count // 200)
        return f"{minutes} min read"


class County(models.Model):
    """Model for county presence tracking"""
    PRESENCE_CHOICES = [
        ('active', 'Active - Full Operations'),
        ('growing', 'Growing - Establishing Presence'),
        ('starting', 'Starting - Initial Contact'),
        ('planned', 'Planned - Not Yet Started'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    code = models.CharField(max_length=10, help_text="County code e.g. 001", blank=True)
    presence_status = models.CharField(max_length=20, choices=PRESENCE_CHOICES, default='planned')
    coordinator_name = models.CharField(max_length=100, blank=True)
    coordinator_phone = models.CharField(max_length=20, blank=True)
    members_count = models.PositiveIntegerField(default=0)
    offices_count = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='counties/', blank=True, null=True, help_text="Header image for the county page")
    description = models.TextField(blank=True, help_text="General introduction about the county")
    notes = models.TextField(blank=True, verbose_name="Economic Plan", help_text="Detailed economic revolution plan")
    
    class Meta:
        ordering = ['name']
        verbose_name = 'County'
        verbose_name_plural = 'Counties'
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Constituency(models.Model):
    """Constituency within a county (for MP aspirants)"""
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    county = models.ForeignKey(County, on_delete=models.CASCADE, related_name='constituencies')
    description = models.TextField(blank=True, help_text="Overview of the constituency")
    economic_focus = models.TextField(blank=True, help_text="Local economic priorities and Ukweli Party agenda")
    key_priorities = models.TextField(blank=True, help_text="Line-separated constituency priorities")

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Constituencies'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class HomeVideo(models.Model):
    """Model for homepage video section"""
    title = models.CharField(max_length=200, help_text="e.g. Watch The Message")
    description = models.TextField(blank=True, help_text="Short description or quote")
    video_file = models.FileField(upload_to='videos/', blank=True, null=True, help_text="Upload a video file (MP4)")
    video_url = models.URLField(blank=True, null=True, help_text="YouTube or Vimeo URL (overrides uploaded file)")
    thumbnail = models.ImageField(upload_to='videos/thumbnails/', blank=True, null=True, help_text="Cover image for the video")
    button_text = models.CharField(max_length=50, default="View More Videos", help_text="Text for the call-to-action button")
    button_url = models.CharField(max_length=200, default="/gallery/", help_text="URL for the button")
    is_active = models.BooleanField(default=True, help_text="Only one active video will be shown")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Home Video'
        verbose_name_plural = 'Home Videos'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def __str__(self):
        return self.title

    def get_embed_url(self):
        """Convert standard YouTube/Vimeo URLs to embed URLs"""
        if not self.video_url:
            return None
        
        # YouTube Logic
        import re
        youtube_regex = (
            r'(?:https?:\/\/)?(?:www\.)?'
            r'(?:youtube\.com\/(?:[^\/\n\s]+\/\S+\/|(?:v|e(?:mbed)?)\/|\S*?[?&]v=)|youtu\.be\/)'
            r'([a-zA-Z0-9_-]{11})'
        )
        match = re.search(youtube_regex, self.video_url)
        if match:
            video_id = match.group(1)
            # Use youtube-nocookie and SITE_BASE_URL to fix Error 153 on localhost
            return f"https://www.youtube-nocookie.com/embed/{video_id}?rel=0&origin={settings.SITE_BASE_URL}"
            
        return self.video_url


class CarouselImage(models.Model):
    """Homepage carousel image"""
    title = models.CharField(max_length=200, help_text='Image title/description')
    image = models.ImageField(upload_to='carousel/', help_text='Carousel image (recommended: 1200x400px)')
    cropping = ImageRatioField('image', '1200x500', help_text='Crop for carousel display')
    order = models.IntegerField(default=0, help_text='Display order (lower numbers appear first)')
    is_active = models.BooleanField(default=True, help_text='Show this image in the carousel')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = 'Carousel Image'
        verbose_name_plural = 'Carousel Images'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def __str__(self):
        return self.title


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.email

class PartyReport(models.Model):
    """Generic model for background-generated reports (e.g. Aspirant List)"""
    REPORT_TYPES = [
        ('aspirants_list', 'Full Aspirants List'),
        ('financial_summary', 'Financial Summary'),
    ]
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    pdf_file = models.FileField(storage=private_document_storage, upload_to='reports/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_report_type_display()} - {self.created_at.strftime('%Y-%m-%d')}"




class FloatingImage(models.Model):
    """Floating images for hero section"""
    POSITION_CHOICES = (
        ('hero_right', 'Hero Section (Right)'),
        ('hero_left', 'Hero Section (Left)'),
    )
    
    name = models.CharField(max_length=100, help_text="Internal name for identification")
    image = models.ImageField(upload_to='floating/', help_text="Use transparent PNG for best results")
    position = models.CharField(max_length=20, choices=POSITION_CHOICES, default='hero_right')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    def __str__(self):
        return f"{self.name} ({self.get_position_display()})"



class Tribe(models.Model):
    """Model for dynamic Tribe content (Community letters)"""
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    intro = models.TextField(help_text="Short drop-cap introduction")
    content = CKEditor5Field(help_text='Full letter content', config_name='extends')
    image = models.ImageField(upload_to='tribes/', blank=True, null=True, help_text="Featured image for the tribe page")
    cropping = ImageRatioField('image', '800x450', free_crop=True, help_text="Crop for optimal display")
    color_class = models.CharField(max_length=50, help_text="Tailwind class e.g. text-brand-green")
    icon = models.TextField(help_text="SVG code for the icon")
    order = models.IntegerField(default=0, help_text="Display order")
    
    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Tribe'
        verbose_name_plural = 'Tribes'

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('tribe_detail', kwargs={'slug': self.slug})


