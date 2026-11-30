import uuid
from django.contrib.auth.models import User
from django.db import models


class GovernmentScheme(models.Model):
    LEVEL_CHOICES = [
        ('central', 'Central Government'),
        ('state', 'State Government'),
    ]

    name = models.CharField(max_length=200)
    ministry = models.CharField(max_length=160)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='central')
    target_msme_categories = models.CharField(
        max_length=120,
        default='micro,small,medium',
        help_text="Comma-separated: micro,small,medium,large",
    )
    target_sectors = models.CharField(
        max_length=255,
        default='all',
        help_text="Comma-separated sector keys or 'all'.",
    )
    max_investment_lakhs = models.DecimalField(max_digits=10, decimal_places=2, default=5000.00)
    benefit_summary = models.CharField(max_length=255)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_level_display()})"

    def is_eligible_for(self, enterprise):
        cats = [c.strip().lower() for c in self.target_msme_categories.split(',')]
        secs = [s.strip().lower() for s in self.target_sectors.split(',')]
        cat_ok = 'all' in cats or enterprise.msme_category.lower() in cats
        sec_ok = 'all' in secs or enterprise.sector.lower() in secs
        inv_ok = enterprise.investment_lakhs <= self.max_investment_lakhs
        return self.is_active and cat_ok and sec_ok and inv_ok


class SchemeApplication(models.Model):
    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('under_review', 'Under Review'),
        ('sanctioned', 'Sanctioned'),
        ('rejected', 'Rejected'),
    ]

    reference_id = models.CharField(max_length=24, unique=True, editable=False)
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheme_applications')
    enterprise = models.ForeignKey(
        'accounts.EnterpriseProfile',
        on_delete=models.CASCADE,
        related_name='scheme_applications',
    )
    scheme = models.ForeignKey(GovernmentScheme, on_delete=models.CASCADE, related_name='applications')
    requested_amount_lakhs = models.DecimalField(max_digits=10, decimal_places=2)
    project_justification = models.TextField()
    bank_account_last4 = models.CharField(max_length=4, default='1234')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='applied')
    reviewer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.reference_id:
            self.reference_id = f"SCH-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_id} - {self.scheme.name}"
