from decimal import Decimal

from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe
from image_cropping.templatetags.cropping import cropped_thumbnail
from django.utils.html import format_html, mark_safe
from django.urls import path, reverse
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import Leader, LeaderImage, ManifestoItem, ManifestoEvidence, GalleryPost, PostImage, Event, Resource, ContactMessage, BlogPost, County, PageContent, HomeVideo, GatePass, NewsletterSubscriber, CarouselImage, Constituency, FloatingImage, Splash, Tribe
from .models_site_settings import SiteSettings
from .models_monitoring import ErrorEvent, ErrorIssue
from .services.newswire_review import review_notifications

class LeaderImageInline(TabularInline):
    model = LeaderImage
    extra = 1

@admin.register(Leader)
class LeaderAdmin(ModelAdmin):
    list_display = ('name', 'role', 'order')
    inlines = [LeaderImageInline]

class EvidenceInline(TabularInline):
    model = ManifestoEvidence
    extra = 1

@admin.register(ManifestoItem)
class ManifestoAdmin(ModelAdmin):
    list_display = ('title', 'slug', 'order')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [EvidenceInline]

class PostImageInline(TabularInline):
    model = PostImage
    extra = 1
    max_num = 7

@admin.register(GalleryPost)
class GalleryAdmin(ModelAdmin):
    list_display = ('title', 'created_at')
    inlines = [PostImageInline]

@admin.register(GatePass)
class GatePassAdmin(ModelAdmin):
    list_display = ('code', 'event_info', 'created_at')
    list_filter = ('event__is_completed', 'event', 'created_at')
    search_fields = ('code', 'event__title')
    actions = ['delete_completed_event_passes']

    @admin.display(description='Event (Total Downloads)')
    def event_info(self, obj):
        return f"{obj.event.title} ({obj.event.gate_pass_downloads})"

    change_list_template = 'admin/core/gatepass/change_list.html'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['total_downloads'] = GatePass.objects.count()
        return super().changelist_view(request, extra_context=extra_context)

    @admin.action(description="Delete passes for COMPLETED events")
    def delete_completed_event_passes(self, request, queryset):
        # We delete passes where the event is marked is_completed=True
        # Note: 'queryset' is what the user selected. If they select all, it works.
        # But usually actions apply to selection. 
        # If the user wants to delete *all* irrespective of selection, we might need a different approach or just instruct them to "Select All".
        # Let's stick to standard Django action behavior: apply to selected.
        # But to be helpful, let's filter the selected ones to only delete if event is completed.
        
        # Actually, standard requirement "allow admin to be able to delete the data" usually means bulk delete.
        # Let's just allow standard delete but provide the filter so they can easily find them.
        # AND provide an action that specifically deletes ONLY completed ones from the selection.
        
        deleted_count, _ = queryset.filter(event__is_completed=True).delete()
        self.message_user(request, f"Deleted {deleted_count} gate passes for completed events.")

class GatePassInline(TabularInline):
    model = GatePass
    extra = 0
    readonly_fields = ('code', 'created_at')
    can_delete = False

@admin.register(Event)
class EventAdmin(ModelAdmin):
    @display(
        description="Status",
        ordering="is_completed",
        label={
            True: "Completed",
            False: "Upcoming",
        }
    )
    def display_status(self, obj):
        return obj.is_completed

    list_display = ('title', 'location', 'date', 'display_status', 'gate_pass_downloads')
    list_filter = ('is_completed', 'date')
    search_fields = ('title', 'location')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [GatePassInline]


@admin.register(Resource)
class ResourceAdmin(ModelAdmin):
    change_list_template = 'admin/core/resource/change_list.html'
    list_display = ('title', 'category', 'uploaded_at', 'is_public')
    list_filter = ('category', 'is_public', 'uploaded_at')
    search_fields = ('title', 'description')
    date_hierarchy = 'uploaded_at'
    list_per_page = 25
    save_on_top = True
    fieldsets = (
        (None, {
            'fields': ('title', 'description', 'file'),
        }),
        ('Publication', {
            'fields': ('category', 'is_public'),
            'description': 'Choose the public folder where this resource belongs. Other is for general reference files, meeting agendas, event programmes, blank forms, and press kits.',
        }),
    )

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        if object_id is None:
            extra_context['resource_upload_heading'] = 'Add a resource to the archive'
            extra_context['resource_upload_help'] = 'Add a title, select the file, then choose the folder where visitors should find it.'
        return super().changeform_view(request, object_id, form_url, extra_context)

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        selected_category = request.GET.get('category__exact', '')
        valid_categories = dict(Resource.CATEGORY_CHOICES)
        if selected_category not in valid_categories:
            selected_category = ''
        extra_context['selected_resource_category'] = selected_category
        extra_context['selected_resource_category_label'] = valid_categories.get(selected_category, '')
        extra_context['resource_categories'] = [
            {
                'key': key,
                'label': label,
                'list_url': f'?category__exact={key}',
                'add_url': f'add/?category={key}',
            }
            for key, label in Resource.CATEGORY_CHOICES
        ]
        return super().changelist_view(request, extra_context)


@admin.register(ContactMessage)
class ContactMessageAdmin(ModelAdmin):
    @display(
        description="Status",
        ordering="is_read",
        label={
            True: "Read",
            False: "Unread",
        }
    )
    def display_status(self, obj):
        return obj.is_read

    list_display = ('name', 'email', 'subject', 'display_status', 'created_at')
    list_filter = ('is_read', 'subject', 'created_at')
    search_fields = ('name', 'email', 'message')
    readonly_fields = ('name', 'email', 'phone', 'subject', 'message', 'created_at')
    ordering = ['-created_at']
    
    # Actions
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'{queryset.count()} message(s) marked as read.')
    mark_as_read.short_description = "Mark selected messages as read"
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f'{queryset.count()} message(s) marked as unread.')
    mark_as_unread.short_description = "Mark selected messages as unread"
    
    # Automatically mark as read when opened
    def change_view(self, request, object_id, form_url='', extra_context=None):
        ContactMessage.objects.filter(id=object_id).update(is_read=True)
        return super().change_view(request, object_id, form_url, extra_context)
    
    # Fieldsets for better organization
    fieldsets = (
        ('Sender Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Message Details', {
            'fields': ('subject', 'message')
        }),
        ('Status', {
            'fields': ('is_read', 'created_at')
        }),
    )


from image_cropping import ImageCroppingMixin
from .widgets import ImageCropFieldWidget
from .carousel_form import CarouselImageForm, CarouselListFormSet, CarouselTimingForm
from .forms import BlogPostForm
from .utils.image_processing import crop_image

# Import SiteSettings after models are loaded
from .models_site_settings import SiteSettings
from .models_monitoring import ErrorEvent, ErrorIssue

class EditorialStateFilter(admin.SimpleListFilter):
    title = "editorial status"
    parameter_name = "editorial_state"

    def lookups(self, request, model_admin):
        return [("draft", "Draft"), ("review", "Awaiting review"), ("published", "Published")]

    def queryset(self, request, queryset):
        if self.value() == "draft":
            return queryset.filter(is_published=False, review_submitted_at__isnull=True)
        if self.value() == "review":
            return queryset.filter(is_published=False, review_submitted_at__isnull=False)
        if self.value() == "published":
            return queryset.filter(is_published=True)
        return queryset


@admin.register(BlogPost)
class BlogPostAdmin(ModelAdmin):
    form = BlogPostForm
    change_form_template = "admin/core/blogpost/change_form.html"
    warn_unsaved_form = True
    actions = ['submit_for_review', 'return_to_draft', 'publish_reviewed', 'delete_selected']

    def get_urls(self):
        return [
            path(
                'review-notifications/',
                self.admin_site.admin_view(require_safe(self.review_notification_menu)),
                name='core_blogpost_review_notifications',
            ),
        ] + super().get_urls()

    def review_notification_menu(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied
        return render(request, 'admin/core/blogpost/review_notification_update.html', {
            'news_reviews': review_notifications(),
        })

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            for name in ('return_to_draft', 'publish_reviewed', 'delete_selected'):
                actions.pop(name, None)
        return actions

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset if request.user.is_superuser else queryset.filter(is_published=False)

    def has_change_permission(self, request, obj=None):
        if not request.user.is_superuser and obj is not None and (obj.is_published or obj.review_submitted_at):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return ('review_submitted_at',)
        return ('is_published', 'is_featured', 'review_submitted_at')

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = {**(extra_context or {}), 'can_publish_news': request.user.is_superuser}
        if request.method == 'POST' and object_id and object_id.isdecimal():
            with transaction.atomic():
                BlogPost.objects.select_for_update().filter(pk=unquote(object_id)).first()
                return super().changeform_view(request, object_id, form_url, extra_context)
        return super().changeform_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        from .cache_utils import invalidate_content_cache, invalidate_home_cache

        approval = request.POST.get('_approve_publish')
        if approval is not None:
            if (
                not request.user.is_superuser or not change
                or not obj.review_submitted_at or approval != obj.review_submitted_at.isoformat()
            ):
                raise PermissionDenied
            obj.is_published = True
        if not request.user.is_superuser:
            obj.is_published = False
            if not change:
                obj.is_featured = False
        if obj.is_published:
            obj.review_submitted_at = None
        super().save_model(request, obj, form, change)
        if approval is not None:
            self.log_change(request, obj, 'Approved and published from the review form.')
        transaction.on_commit(invalidate_home_cache, robust=True)
        transaction.on_commit(invalidate_content_cache, robust=True)

    def _transition_selected(self, request, queryset, *, pending, updates, description):
        from .cache_utils import invalidate_content_cache, invalidate_home_cache

        with transaction.atomic():
            posts = list(queryset.filter(is_published=False, review_submitted_at__isnull=not pending)
                         .order_by('pk').select_for_update())
            if posts:
                BlogPost.objects.filter(pk__in=[post.pk for post in posts]).update(
                    **updates, updated_at=timezone.now()
                )
                for post in posts:
                    self.log_change(request, post, description)
                if updates.get('is_published'):
                    transaction.on_commit(invalidate_home_cache, robust=True)
                    transaction.on_commit(invalidate_content_cache, robust=True)
        self.message_user(request, f'{len(posts)} article(s). {description}')

    @admin.action(permissions=['change'], description='Submit drafts for review')
    def submit_for_review(self, request, queryset):
        self._transition_selected(request, queryset, pending=False,
                                  updates={'review_submitted_at': timezone.now()}, description='Submitted for review')

    @admin.action(permissions=['change'], description='Return to draft for edits')
    def return_to_draft(self, request, queryset):
        if not request.user.is_superuser:
            raise PermissionDenied
        self._transition_selected(request, queryset, pending=True,
                                  updates={'review_submitted_at': None}, description='Returned to draft')

    @admin.action(permissions=['change'], description='Publish reviewed articles')
    def publish_reviewed(self, request, queryset):
        if not request.user.is_superuser:
            raise PermissionDenied
        self._transition_selected(request, queryset, pending=True,
                                  updates={'is_published': True, 'review_submitted_at': None}, description='Published')

    def delete_queryset(self, request, queryset):
        """
        Override bulk delete to ensure cache is invalidated.
        """
        # We can either iterate and call delete() on each instance
        # or use delete() on queryset and then invalidate manually.
        # Given we want to ensure any custom logic in delete() runs, iteration is safer
        # though slower. But for blogs, volume is low enough.
        # However, standard Django delete_selected actually uses delete() on queryset by default
        # unless we override this.
        # Let's do bulk delete then invalidate for performance, matching User expectation
        # unless there truly is critical logic in model.delete(). 
        # The only logic in model.delete() is cache invalidation.
        # So manual invalidation here is fine.
        
        count, _ = queryset.delete()
        
        from .cache_utils import invalidate_home_cache, invalidate_content_cache
        invalidate_home_cache()
        invalidate_content_cache()
        
        self.message_user(request, f"Successfully deleted {count} blog posts.")
    @display(
        description="Published",
        ordering="is_published",
        label={
            "Published": "success",
            "Awaiting review": "warning",
            "Draft": "info",
        }
    )
    def display_published(self, obj):
        return "Published" if obj.is_published else ("Awaiting review" if obj.review_submitted_at else "Draft")

    list_display = ('title', 'category', 'author', 'is_featured', 'display_published', 'views', 'created_at')
    list_filter = (EditorialStateFilter, 'category', 'created_at')
    search_fields = ('title', 'excerpt', 'content')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ['-created_at']
    
    fieldsets = (
        ("Article", {"fields": ("title", "excerpt", "content")}),
        ("Cover image", {"fields": ("image", "cropping")}),
        ("Video", {"fields": ("video_url", "video_file"), "classes": ("collapse",)}),
        ("Post details", {"fields": ("category", "author", "slug"), "classes": ("post-side",)}),
        ("Publishing", {"fields": ("is_published", "is_featured", "review_submitted_at"), "classes": ("post-side",)}),
    )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial.setdefault("is_published", False)
        return initial


@admin.register(County)
class CountyAdmin(ModelAdmin):
    list_display = ('name', 'code', 'presence_status', 'coordinator_name', 'members_count', 'offices_count')
    list_filter = ('presence_status',)
    search_fields = ('name', 'coordinator_name')
    list_editable = ('presence_status', 'members_count', 'offices_count')
    ordering = ['name']
    prepopulated_fields = {'slug': ('name',)}
    
    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'code', 'presence_status')
        }),
        ('Page Content', {
            'fields': ('image', 'description', 'notes')
        }),
        ('Stats & Coordinator', {
            'fields': ('members_count', 'offices_count', 'coordinator_name', 'coordinator_phone')
        }),
    )

    def save_model(self, request, obj, form, change):
        from .cache_utils import invalidate_county_cache
        super().save_model(request, obj, form, change)
        invalidate_county_cache()

@admin.register(PageContent)
class PageContentAdmin(ModelAdmin):
    list_display = ('page_name', 'title', 'kpi_value')
    search_fields = ('page_name', 'title', 'content')

@admin.register(HomeVideo)
class HomeVideoAdmin(ModelAdmin):
    list_display = ('title', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'description')
    list_editable = ('is_active',)

@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(ModelAdmin):
    list_display = ('email', 'created_at', 'is_active')
    list_filter = ('is_active', 'created_at')
    search_fields = ('email',)

@admin.register(CarouselImage)
class CarouselImageAdmin(ModelAdmin):
    form = CarouselImageForm
    list_before_template = 'admin/core/carouselimage/playback.html'
    list_display = ('slide', 'order', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    list_editable = ('order', 'is_active')
    search_fields = ('title',)
    ordering = ['order', '-created_at']

    @admin.display(description="Slide", ordering="title")
    def slide(self, obj):
        try:
            src = cropped_thumbnail({}, obj, "cropping", width=240) if obj.image else None
        except (OSError, TypeError, ValueError):
            src = None
        preview = format_html('<img src="{}" alt="" loading="lazy">', src) if src else "No preview"
        return format_html('<span class="carousel-entry">{}<strong>{}</strong></span>', preview, obj.title)

    def get_changelist_formset(self, request, **kwargs):
        class SlideFormSet(CarouselListFormSet):
            timing = getattr(request, "carousel_timing", None)

        return super().get_changelist_formset(request, formset=SlideFormSet, **kwargs)

    def changelist_view(self, request, extra_context=None):
        if not self.has_change_permission(request) or "_popup" in request.GET:
            return super().changelist_view(request, extra_context)

        current = SiteSettings.get_settings()
        saving = request.method == "POST" and "_save" in request.POST and "seconds" in request.POST
        timer = CarouselTimingForm(
            request.POST if saving else None,
            initial={"seconds": Decimal(current.carousel_duration) / 1000,
                     "original_ms": current.carousel_duration},
        )
        context = {**(extra_context or {}), "timer": timer}
        if not saving:
            return super().changelist_view(request, context)

        # The timer and inline slide edits share the same Save button and transaction.
        request.carousel_timing = timer
        with transaction.atomic():
            response = super().changelist_view(request, context)
            if (response.status_code == 302 and response.url == request.get_full_path()
                    and timer.is_valid()):
                duration = int(timer.cleaned_data["seconds"] * 1000)
                if duration != timer.cleaned_data["original_ms"]:
                    current.carousel_duration = duration
                    current.save(update_fields=["carousel_duration", "updated_at"])
                    self.log_change(request, current, f"Changed carousel interval to {duration} ms.")
                    self.message_user(request, f"Carousel updated to {duration / 1000:g} seconds per slide.")
            return response
    
    fieldsets = (
        ('Homepage slide', {
            'fields': ('title', 'image', 'cropping'),
        }),
        ('Display settings', {
            'fields': (('order', 'is_active'),),
        }),
    )

@admin.register(Constituency)
class ConstituencyAdmin(ModelAdmin):
    list_display = ('name', 'county', 'slug')
    list_filter = ('county',)
    search_fields = ('name', 'county__name')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(FloatingImage)
class FloatingImageAdmin(ModelAdmin):
    list_display = ('name', 'position', 'is_active', 'created_at')
    list_filter = ('position', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('name',)

@admin.register(SiteSettings)
class SiteSettingsAdmin(ImageCroppingMixin, ModelAdmin):
    """
    Admin interface for site-wide settings including logo upload.
    This is a singleton - only one instance exists.
    """
    def get_urls(self):
        return [
            path("copy/", self.admin_site.admin_view(self.public_site_copy),
                 name="core_sitesettings_copy"),
        ] + super().get_urls()

    def public_site_copy(self, request):
        from .site_copy_admin import edit_site_copy

        return edit_site_copy(self, request)

    @admin.display(description="Website content")
    def public_site_copy_link(self, obj):
        return format_html('<a href="{}">Open website text editor</a>',
                           reverse("admin:core_sitesettings_copy"))

    readonly_fields = ("public_site_copy_link",)

    def has_add_permission(self, request):
        # Only allow one instance
        return not SiteSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of the singleton
        return False
    
    def get_object(self, request, object_id=None, from_field=None):
        # Always return the singleton instance
        obj, created = SiteSettings.objects.get_or_create(pk=1)
        return obj
    
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Ensure ImageCropWidget is used for cropping fields"""
        from image_cropping.fields import ImageRatioField
        from image_cropping.widgets import ImageCropWidget
        
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        
        if isinstance(db_field, ImageRatioField):
            formfield.widget = ImageCropWidget()
        
        return formfield
    
    list_display = ('site_name', 'site_tagline', 'theme', 'font_family', 'updated_at')
    fieldsets = (
        ("Edit the website", {
            "fields": ("public_site_copy_link",),
            "description": "Write homepage messages, update announcements, and edit wording by page.",
        }),
        ('Appearance (Theme & Typography)', {
            'fields': ('theme', 'font_family'),
            'description': 'Switch the visual theme (11 themes including Civic Brutalist) and typography across the entire website instantly.'
        }),
        ('Logo Settings', {
            'fields': ('logo', 'logo_cropping', 'logo_square'),
            'description': 'Upload the main party logo. The logo will be displayed on the homepage and throughout the site. If no logo is uploaded, the default static logo will be used.'
        }),
        ('Site Information', {
            'fields': ('site_name', 'site_tagline')
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'contact_phone')
        }),
        ('Social Media', {
            'fields': ('twitter_handle', 'facebook_url', 'youtube_url'),
            'classes': ('collapse',)
        }),
        ('Carousel Settings', {
            'fields': ('carousel_duration',),
            'description': 'Set how long each carousel image is displayed (in milliseconds). Default is 3000ms (3 seconds). Minimum is 2000ms (2 seconds).'
        }),
    )
    
    class Media:
        js = ('js/admin_crop_preview.js',)
        css = {
            'all': ('image_cropping/css/jquery.Jcrop.min.css',)
        }


@admin.register(Splash)
class SplashAdmin(ModelAdmin):
    list_display = ('title', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('title',)


@admin.register(Tribe)
class TribeAdmin(ImageCroppingMixin, ModelAdmin):
    list_display = ('title', 'slug', 'color_class', 'order')
    search_fields = ('title', 'intro', 'content')
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ('order',)
    
    fieldsets = (
        ('Identity', {
            'fields': ('title', 'slug', 'order'),
            'classes': ('tab-identity',)
        }),
        ('Appearance', {
            'fields': ('color_class', 'icon', 'image', 'cropping'),
            'description': 'Customize the visual style of the tribe letter.',
        }),
        ('Letter Content', {
            'fields': ('intro', 'content'),
            'classes': ('tab-content',)
        }),
    )



class ErrorEventInline(TabularInline):
    model = ErrorEvent
    extra = 0
    can_delete = False
    readonly_fields = ('timestamp', 'method', 'path', 'status_code', 'user', 'ip_address', 'release')
    fields = ('timestamp', 'method', 'path', 'status_code', 'user', 'ip_address', 'release')
    max_num = 15


@admin.register(ErrorIssue)
class ErrorIssueAdmin(ModelAdmin):
    list_display = ('exception_type', 'level', 'status', 'occurrence_count', 'culprit', 'last_seen', 'open_in_mastercheck')
    list_filter = ('status', 'level')
    search_fields = ('exception_type', 'message', 'culprit', 'fingerprint')
    readonly_fields = ('fingerprint', 'first_seen', 'last_seen', 'occurrence_count', 'resolved_at', 'resolved_by')
    inlines = [ErrorEventInline]
    actions = ['action_mark_resolved', 'action_mark_ignored', 'action_mark_unresolved']

    @display(description="MasterCheck")
    def open_in_mastercheck(self, obj):
        url = reverse('mastercheck_issue_detail', args=[obj.pk])
        return mark_safe(
            f'<a href="{url}" style="background:#E60000;color:#fff;padding:4px 10px;'
            f'border-radius:6px;font-weight:700;font-size:12px;text-decoration:none;">Inspect &rarr;</a>'
        )

    @admin.action(description="Mark selected issues as Resolved")
    def action_mark_resolved(self, request, queryset):
        for issue in queryset:
            issue.mark_resolved(user=request.user)

    @admin.action(description="Mark selected issues as Ignored")
    def action_mark_ignored(self, request, queryset):
        queryset.update(status='ignored')

    @admin.action(description="Reopen selected issues as Unresolved")
    def action_mark_unresolved(self, request, queryset):
        queryset.update(status='unresolved', resolved_at=None, resolved_by=None)
