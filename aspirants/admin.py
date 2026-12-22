from collections import Counter

from django.contrib import admin, messages
from django.db import transaction
from django.utils.html import format_html, mark_safe
from django.urls import reverse
from unfold.admin import ModelAdmin
from image_cropping import ImageCroppingMixin

from .models import LeadershipRole, Aspirant, AspirantRegistration
from .review import review_application, send_approval_email


@admin.register(LeadershipRole)
class LeadershipRoleAdmin(ModelAdmin):
    list_display = ('title', 'slug', 'updated_at')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title', 'description')
    fieldsets = (
        (None, {
            'fields': ('title', 'slug', 'icon_svg_path')
        }),
        ('Role Details', {
            'fields': ('description', 'responsibilities', 'party_context', 'prospects')
        }),
        ('Candidate Info', {
            'fields': ('candidate_name', 'image', 'video_url')
        }),
    )


@admin.register(Aspirant)
class AspirantAdmin(ImageCroppingMixin, ModelAdmin):
    list_display = ('name', 'role', 'county', 'constituency', 'is_active')
    list_filter = ('role', 'is_active', 'county', 'constituency__county')
    search_fields = ('name', 'county__name', 'constituency__name', 'description')
    list_editable = ('is_active',)
    autocomplete_fields = ['county', 'constituency']

    fieldsets = (
        (None, {
            'fields': ('role', 'name', 'is_active')
        }),
        ('Jurisdiction', {
            'fields': ('county', 'constituency', 'ward'),
            'description': "Select County for Governor/Senator. Select Constituency for MP. Select Ward for MCA."
        }),
        ('Media', {
            'fields': ('profile_image', 'cropping', 'video_url')
        }),
        ('Profile', {
            'fields': ('description', 'manifesto')
        }),
        ('Social Media', {
            'fields': ('social_handle_twitter', 'social_handle_facebook')
        }),
    )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Ensure ImageCropWidget is used for cropping fields"""
        from image_cropping.fields import ImageRatioField
        from image_cropping.widgets import ImageCropWidget

        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)

        if isinstance(db_field, ImageRatioField):
            formfield.widget = ImageCropWidget()

        return formfield


@admin.register(AspirantRegistration)
class AspirantRegistrationAdmin(ModelAdmin):
    list_display = ('surname', 'other_names', 'position', 'county', 'status', 'approval_email_status', 'is_verified', 'created_at', 'admin_photo_thumbnail', 'download_pdf_link')
    list_select_related = ('county',)
    list_filter = ('status', 'position', 'county', 'is_verified', 'membership_status', 'created_at')
    search_fields = ('surname', 'other_names', 'id_number', 'phone_number', 'county__name', 'constituency', 'ward')
    list_editable = ('is_verified',)
    readonly_fields = ('admin_photo', 'download_pdf_button', 'created_at', 'updated_at', 'status', 'approval_email_sent_at')
    ordering = ['-created_at']
    actions = ['start_review', 'approve_aspirants', 'reject_aspirants', 'retry_approval_emails']

    @admin.action(permissions=['change'], description='Mark selected applications under review')
    def start_review(self, request, queryset):
        self._review_selected(request, queryset, 'under_review')

    @admin.action(permissions=['change'], description='Approve selected applications and email applicants')
    def approve_aspirants(self, request, queryset):
        self._review_selected(request, queryset, 'approved')

    @admin.action(permissions=['change'], description='Reject selected applications')
    def reject_aspirants(self, request, queryset):
        self._review_selected(request, queryset, 'rejected')

    @admin.action(permissions=['change'], description='Send unsent approval emails')
    def retry_approval_emails(self, request, queryset):
        ids = list(queryset.filter(status='approved').values_list('pk', flat=True))
        transaction.on_commit(lambda: self._send_approval_emails(request, ids))

    def _review_selected(self, request, queryset, status):
        changed_ids = []
        ids = list(queryset.values_list('pk', flat=True))
        for pk in ids:
            application = review_application(pk, status)
            if application is not None:
                changed_ids.append(pk)
                self.log_change(request, application, f"Status changed to {application.get_status_display()}.")
        label = dict(AspirantRegistration.APPLICATION_STATUS_CHOICES)[status]
        self.message_user(request, f"{len(changed_ids)} moved to {label}. {len(ids) - len(changed_ids)} skipped.")
        if status == 'approved' and changed_ids:
            transaction.on_commit(lambda: self._send_approval_emails(request, changed_ids))

    def _send_approval_emails(self, request, ids):
        results = Counter(send_approval_email(pk) for pk in ids)
        labels = {
            'sent': 'sent', 'missing_email': 'missing an email address',
            'failed': 'failed', 'not_configured': 'skipped because email delivery is not configured',
            'skipped': 'already sent or no longer eligible',
        }
        summary = ', '.join(f"{count} {labels[result]}" for result, count in results.items())
        level = messages.WARNING if any(results[key] for key in ('failed', 'missing_email', 'not_configured')) else messages.INFO
        self.message_user(request, f"Approval emails: {summary or 'no eligible applications'}.", level=level)

    @admin.display(description='Approval email')
    def approval_email_status(self, obj):
        if obj.status != 'approved':
            return '—'
        if obj.approval_email_sent_at:
            return 'Sent'
        return 'Not sent' if obj.email else 'No email address'

    fieldsets = (
        ('Actions', {
            'fields': ('download_pdf_button', 'admin_photo', 'is_verified')
        }),
        ('Personal Information', {
            'fields': ('surname', 'other_names', 'id_number', 'date_of_birth', 'photo')
        }),
        ('Contact Details', {
            'fields': ('phone_number', 'email')
        }),
        ('Position of Interest', {
            'fields': ('position', 'is_incumbent', 'membership_status')
        }),
        ('Jurisdiction', {
            'fields': ('county', 'constituency', 'ward'),
            'classes': ('collapse',),
        }),
        ('Status', {
            'fields': ('status', 'payment_status', 'approval_email_sent_at'),
            'description': 'Use the actions on the application list to review, approve, reject, or send an unsent approval email.',
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
        ('Declaration', {
            'fields': ('agreed_to_terms',)
        }),
    )

    def admin_photo_thumbnail(self, obj):
        if obj.photo:
            return format_html(
                '<a href="{}">Download private photo</a>',
                reverse('aspirants:download_application_photo', args=[obj.uuid]),
            )
        return "-"
    admin_photo_thumbnail.short_description = 'Photo'

    def admin_photo(self, obj):
        if obj.photo:
            return format_html(
                '<a href="{}">Download private photo</a>',
                reverse('aspirants:download_application_photo', args=[obj.uuid]),
            )
        return "No Photo"
    admin_photo.short_description = 'Passport Photo Preview'

    def download_pdf_link(self, obj):
        url = reverse('aspirants:download_aspirant_pdf', args=[obj.uuid])
        return mark_safe(f'<a href="{url}" target="_blank" style="color:#d32f2f; font-weight:bold;">PDF</a>')
    download_pdf_link.short_description = 'PDF'

    def download_pdf_button(self, obj):
        if obj.uuid:
            url = reverse('aspirants:download_aspirant_pdf', args=[obj.uuid])
            return mark_safe(f'''
                <a href="{url}" target="_blank" class="button" style="background-color:#d32f2f; color:white; padding:10px 15px; text-decoration:none; border-radius:4px; font-weight:bold;">
                    Download Official Profile (PDF)
                </a>
            ''')
        return "-"
    download_pdf_button.short_description = 'Export Profile'

    def save_model(self, request, obj, form, change):
        """Override to invalidate cache when aspirant is saved."""
        with transaction.atomic():
            if change:
                current = self.model.objects.select_for_update().get(pk=obj.pk)
                obj.status = current.status
                obj.approval_email_sent_at = current.approval_email_sent_at
                obj.submitted_at = current.submitted_at
            super().save_model(request, obj, form, change)
        from core.cache_utils import invalidate_aspirant_cache
        invalidate_aspirant_cache()

    def delete_model(self, request, obj):
        """Override to invalidate cache when aspirant is deleted."""
        super().delete_model(request, obj)
        from core.cache_utils import invalidate_aspirant_cache
        invalidate_aspirant_cache()
