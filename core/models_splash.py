"""
Splash screen management model for Ukweli Party platform.
Allows admins to manage the splash screen image directly.
"""
import logging
from django.db import models

logger = logging.getLogger(__name__)

class Splash(models.Model):
    """
    Model for managing the splash screen image.
    Only the latest active splash screen will be displayed.
    """
    ANIMATION_CHOICES = [
        ('palpating', 'Palpating (Pulse)'),
        ('spinning', 'Spinning'),
        ('reveal', 'Logo Reveal (Fade & Scale)'),
        ('floating', 'Floating'),
    ]

    title = models.CharField(max_length=100, default="Main Splash Screen", help_text="Internal name for this splash screen")
    image = models.ImageField(upload_to='site/splash/', help_text="Upload the splash screen image")
    logo_width = models.IntegerField(default=450, help_text="Target width of the logo in pixels. The image will be automatically resized and optimized on upload.")
    animation = models.CharField(
        max_length=20, 
        choices=ANIMATION_CHOICES, 
        default='reveal',
        help_text="Select the animation for the logo"
    )
    is_active = models.BooleanField(default=True, help_text="Only one active splash screen will be shown")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Splash Screen'
        verbose_name_plural = 'Splash Screens'
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.title} ({'Active' if self.is_active else 'Inactive'})"

    def save(self, *args, **kwargs):
        # Only optimize when image is newly uploaded or changed
        should_optimize = bool(self.image)
        if should_optimize and self.pk:
            old_image = Splash.objects.filter(pk=self.pk).values_list('image', flat=True).first()
            if old_image == self.image.name:
                should_optimize = False

        if should_optimize and not self.image.name.endswith('_optimized.webp'):
            try:
                from PIL import Image
                import io
                from django.core.files.base import ContentFile

                img = Image.open(self.image)

                # Only resize if larger than target width
                if img.width > self.logo_width:
                    output_width = self.logo_width
                    ratio = output_width / float(img.width)
                    new_height = int(float(img.height) * ratio)
                    img = img.resize((output_width, new_height), Image.Resampling.LANCZOS)

                # Convert to WebP for maximum performance
                output = io.BytesIO()
                img.save(output, format='WEBP', quality=85, method=6, lossless=False)
                output.seek(0)

                base_name = self.image.name.rsplit('.', 1)[0]
                self.image.save(f"{base_name}_optimized.webp", ContentFile(output.read()), save=False)

            except Exception as e:
                logger.warning("Splash image optimization failed: %s", e)

        # Always ensure is_active uniqueness (latest stays active)
        if self.is_active:
            Splash.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)

        super().save(*args, **kwargs)
        
        # Clear specific splash cache and home cache
        from django.core.cache import cache
        cache.delete('active_site_splash')
        from .cache_utils import invalidate_home_cache
        invalidate_home_cache()

    @classmethod
    def get_active(cls):
        """Get the latest active splash screen"""
        return cls.objects.filter(is_active=True).first()
