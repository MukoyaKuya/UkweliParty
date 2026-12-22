"""
Site-wide settings model for Ukweli Party civic platform.
Allows admins to manage logo, branding, and other site-wide settings.
"""
from django.db import models
from django.core.validators import MinValueValidator
from image_cropping import ImageRatioField


class SiteSettings(models.Model):
    """
    Singleton model for site-wide settings.
    Only one instance should exist.
    """
    THEME_CHOICES = [
        ('ukweli_modern', 'Ukweli Mwanzo Mpya (Default — Forest Green, Crimson & Clean White)'),
        ('brutalist', 'Civic Brutalist (Bold Borders & Hard Shadows)'),
        ('editorial', 'Editorial Civic (Warm Paper & Crisp Magazine Lines)'),
        ('glass', 'Modern Glass (Frosted Glass Cards & Mint Glow)'),
        ('minimal', 'Clean Minimalist (Airy White & Soft Neutral Borders)'),
        ('kenya_heritage', 'Kenya Heritage (Forest Green, Crimson & Warm Sand)'),
        ('midnight', 'Midnight Civic (Sleek Dark Mode & Emerald Accents)'),
        ('pan_african', 'Pan-African Gold (Obsidian, Ochre Gold & Emerald)'),
        ('grassroots', 'Grassroots Earth (Terracotta, Sage & Organic Cream)'),
        ('blueprint', 'Civic Blueprint (Architectural Navy, Sky & Technical Grid)'),
        ('high_contrast', 'High-Contrast Accessible (WCAG AAA Jet Black & Deep Green)'),
        ('soft_neumorphic', 'Soft Civic Pill (Rounded 20px Cards & Gentle Elevation)'),
    ]

    FONT_CHOICES = [
        ('ukweli_mwanzo', 'Ukweli Modern (Barlow Bold Display + Plus Jakarta Sans — Default)'),
        ('oswald', 'Oswald (Bold Condensed — Self-Hosted)'),
        ('inter', 'Inter (Clean Modern Sans)'),
        ('plus_jakarta', 'Plus Jakarta Sans (Geometric Civic Sans)'),
        ('poppins', 'Poppins (Friendly Rounded Sans)'),
        ('montserrat', 'Montserrat (Strong Urban Sans)'),
        ('space_grotesk', 'Space Grotesk (Modernist Tech Sans)'),
        ('playfair', 'Playfair Display + Inter (Editorial Serif & Sans)'),
        ('merriweather', 'Merriweather + Inter (Classic Civic Serif)'),
        ('dm_sans', 'DM Sans (Crisp Minimalist Sans)'),
        ('barlow', 'Barlow (Bold Civic Display)'),
        ('syne', 'Syne + Inter (Avant-Garde Display)'),
    ]

    FONT_CONFIG = {
        'ukweli_mwanzo': {
            'body': "'Plus Jakarta Sans', system-ui, -apple-system, sans-serif",
            'heading': "'Barlow', 'Oswald', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Barlow:ital,wght@0,700;0,800;0,900;1,700;1,800;1,900&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap',
        },
        'oswald': {
            'body': "'Oswald', system-ui, sans-serif",
            'heading': "'Oswald', system-ui, sans-serif",
            'url': None,
        },
        'inter': {
            'body': "'Inter', system-ui, sans-serif",
            'heading': "'Inter', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap',
        },
        'plus_jakarta': {
            'body': "'Plus Jakarta Sans', system-ui, sans-serif",
            'heading': "'Plus Jakarta Sans', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap',
        },
        'poppins': {
            'body': "'Poppins', system-ui, sans-serif",
            'heading': "'Poppins', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800;900&display=swap',
        },
        'montserrat': {
            'body': "'Montserrat', system-ui, sans-serif",
            'heading': "'Montserrat', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800;900&display=swap',
        },
        'space_grotesk': {
            'body': "'Space Grotesk', system-ui, sans-serif",
            'heading': "'Space Grotesk', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap',
        },
        'playfair': {
            'body': "'Inter', system-ui, sans-serif",
            'heading': "'Playfair Display', Georgia, serif",
            'url': 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@700;800;900&display=swap',
        },
        'merriweather': {
            'body': "'Inter', system-ui, sans-serif",
            'heading': "'Merriweather', Georgia, serif",
            'url': 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Merriweather:wght@700;900&display=swap',
        },
        'dm_sans': {
            'body': "'DM Sans', system-ui, sans-serif",
            'heading': "'DM Sans', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700;800;900&display=swap',
        },
        'barlow': {
            'body': "'Barlow', system-ui, sans-serif",
            'heading': "'Barlow', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Barlow:ital,wght@0,400;0,600;0,700;0,800;0,900;1,700;1,800&display=swap',
        },
        'syne': {
            'body': "'Inter', system-ui, sans-serif",
            'heading': "'Syne', system-ui, sans-serif",
            'url': 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Syne:wght@700;800&display=swap',
        },
    }

    THEME_META_COLORS = {
        'ukweli_modern': '#085C2E',
        'brutalist': '#0A2218',
        'editorial': '#FAF8F4',
        'glass': '#0F172A',
        'minimal': '#FFFFFF',
        'kenya_heritage': '#0E7C3A',
        'midnight': '#0B1215',
        'pan_african': '#121212',
        'grassroots': '#166534',
        'blueprint': '#0F294A',
        'high_contrast': '#000000',
        'soft_neumorphic': '#11B24B',
    }
    # Logo Settings
    logo = models.ImageField(
        upload_to='site/logo/',
        blank=True,
        null=True,
        help_text="Main party logo displayed on homepage and throughout the site"
    )
    logo_cropping = ImageRatioField(
        'logo',
        '400x400',
        help_text="Crop the logo for optimal display (square format recommended)"
    )
    
    # Alternative logo formats
    logo_square = models.ImageField(
        upload_to='site/logo/',
        blank=True,
        null=True,
        help_text="Square version of logo (for favicons, social media, etc.)"
    )

    home_mission_banner = models.ImageField(
        upload_to='site/home/',
        blank=True,
        null=True,
        help_text="Optional background image for the homepage second scroll banner.",
    )
    
    # Site Information
    site_name = models.CharField(
        max_length=200,
        default="Ukweli Party",
        help_text="Official site name"
    )
    site_tagline = models.CharField(
        max_length=300,
        default="NGUVU KWA MWANANCHI!",
        blank=True,
        help_text="Site tagline/slogan"
    )
    
    # Contact Information (can be overridden by PageContent)
    contact_email = models.EmailField(
        blank=True,
        help_text="Primary contact email"
    )
    contact_phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Primary contact phone"
    )
    
    # Social Media
    twitter_handle = models.CharField(
        max_length=100,
        blank=True,
        help_text="Twitter handle (without @)"
    )
    facebook_url = models.URLField(
        blank=True,
        help_text="Facebook page URL"
    )
    youtube_url = models.URLField(
        blank=True,
        help_text="YouTube channel URL"
    )
    
    # Appearance (Theme & Typography)
    theme = models.CharField(
        max_length=32,
        choices=THEME_CHOICES,
        default='ukweli_modern',
        help_text="Choose the active visual theme for the entire public website."
    )
    font_family = models.CharField(
        max_length=32,
        choices=FONT_CHOICES,
        default='ukweli_mwanzo',
        help_text="Choose the site-wide typography family."
    )

    # Carousel Settings
    carousel_duration = models.IntegerField(
        default=3000,
        validators=[MinValueValidator(2000)],
        help_text="Carousel image duration in milliseconds (default: 3000 = 3 seconds). Minimum: 2000ms (2 seconds)"
    )
    
    home_section_order = models.JSONField(default=list, editable=False)
    copy_overrides = models.JSONField(default=dict, blank=True, editable=False)

    # Meta Information
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'
    
    def __str__(self):
        return "Site Settings"
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
        # Clear site settings cache
        from django.core.cache import cache
        cache.delete('ukweli_site_settings_v2')
        from .cache_utils import invalidate_home_cache, invalidate_content_cache
        invalidate_home_cache()
        invalidate_content_cache()
    
    @classmethod
    def get_settings(cls):
        """Get or create the singleton instance"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj
    
    @property
    def logo_url(self):
        """Get logo URL, fallback to static if not set"""
        if self.logo:
            return self.logo.url
        return '/static/images/logo.png'
    
    @property
    def logo_square_url(self):
        """Get square logo URL, fallback to static if not set"""
        if self.logo_square:
            return self.logo_square.url
        return '/static/images/logo-192.png'
    
    # Keep methods for backward compatibility
    def get_logo_url(self):
        """Get logo URL, fallback to static if not set"""
        return self.logo_url
    
    def get_logo_square_url(self):
        """Get square logo URL, fallback to static if not set"""
        return self.logo_square_url

    @property
    def font_css_family(self):
        cfg = self.FONT_CONFIG.get(self.font_family, self.FONT_CONFIG['oswald'])
        return cfg['body']

    @property
    def heading_css_family(self):
        cfg = self.FONT_CONFIG.get(self.font_family, self.FONT_CONFIG['oswald'])
        return cfg['heading']

    @property
    def google_fonts_url(self):
        cfg = self.FONT_CONFIG.get(self.font_family, self.FONT_CONFIG['oswald'])
        return cfg['url']

    @property
    def theme_meta_color(self):
        return self.THEME_META_COLORS.get(self.theme, '#0A2218')
