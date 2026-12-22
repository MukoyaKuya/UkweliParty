import uuid
from django.db import models
from .storage import private_member_card_storage

class Member(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    full_name = models.CharField(max_length=255, db_index=True)
    surname = models.CharField(max_length=100, blank=True, null=True)
    other_names = models.CharField(max_length=255, blank=True, null=True)
    id_number = models.CharField(max_length=20, unique=True)
    phone_number = models.CharField(max_length=15, db_index=True)
    email = models.EmailField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    occupation = models.CharField(max_length=100, blank=True, null=True)
    ethnicity = models.CharField(max_length=100, blank=True, null=True)
    sex = models.CharField(max_length=20, choices=[('Male', 'Male'), ('Female', 'Female'), ('Intersex', 'Intersex')], blank=True, null=True)
    special_interest = models.CharField(max_length=100, blank=True, null=True, choices=[('Youth', 'Youth'), ('Women', 'Women'), ('PWD', 'PWD'), ('Elderly', 'Elderly'), ('None', 'None')])
    is_coordinator_applicant = models.BooleanField(default=False, db_index=True)
    
    # Location Details
    county = models.ForeignKey('core.County', on_delete=models.SET_NULL, null=True, blank=True, related_name='members', db_index=True)
    constituency = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    ward = models.CharField(max_length=100, blank=True, null=True)
    polling_center = models.CharField(max_length=100, blank=True, null=True)
    membership_card = models.FileField(upload_to='member_cards/', storage=private_member_card_storage, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    def __str__(self):
        return f"{self.full_name} ({self.id_number})"

    def save(self, *args, **kwargs):
        if not self.full_name and (self.surname or self.other_names):
            self.full_name = f"{self.surname or ''} {self.other_names or ''}".strip()
        super().save(*args, **kwargs)

class CoordinatorApplicant(Member):
    class Meta:
        proxy = True
        verbose_name = 'Coordinator Applicant'
        verbose_name_plural = 'Coordinator Applicants'
