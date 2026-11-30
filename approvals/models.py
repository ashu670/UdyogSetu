import uuid
from datetime import timedelta
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Department(models.Model):
    name = models.CharField(max_length=140, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class LicenseType(models.Model):
    STAGE_CHOICES = [
        ('pre_establishment', 'Pre-Establishment'),
        ('pre_operation', 'Pre-Operation'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='licenses')
    name = models.CharField(max_length=180)
    code = models.CharField(max_length=30, unique=True)
    stage = models.CharField(max_length=25, choices=STAGE_CHOICES, default='pre_establishment')
    applicable_sectors = models.CharField(
        max_length=255,
        default='all',
        help_text="Comma-separated sector codes or 'all'.",
    )
    applicable_pollution = models.CharField(
        max_length=100,
        default='all',
        help_text="Comma-separated pollution categories (white,green,orange,red) or 'all'.",
    )
    min_workforce = models.PositiveIntegerField(default=0)
    sla_days = models.PositiveIntegerField(default=15)
    statutory_fee = models.DecimalField(max_digits=10, decimal_places=2, default=1500.00)
    compliance_frequency_days = models.PositiveIntegerField(
        default=365,
        help_text='Days until post-approval renewal/return is due.',
    )
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['department__name', 'name']

    def __str__(self):
        return f"{self.name} [{self.department.code}]"

    def matches_enterprise(self, sector, pollution, workforce):
        sectors = [s.strip().lower() for s in self.applicable_sectors.split(',')]
        pollutions = [p.strip().lower() for p in self.applicable_pollution.split(',')]
        sector_ok = 'all' in sectors or sector.lower() in sectors
        pollution_ok = 'all' in pollutions or pollution.lower() in pollutions
        workforce_ok = int(workforce) >= self.min_workforce
        return sector_ok and pollution_ok and workforce_ok


class CommonApplication(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('in_review', 'In Review'),
        ('completed', 'Completed'),
    ]

    tracking_id = models.CharField(max_length=24, unique=True, editable=False)
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    enterprise = models.ForeignKey(
        'accounts.EnterpriseProfile',
        on_delete=models.CASCADE,
        related_name='applications',
    )
    project_title = models.CharField(max_length=200)
    project_investment_lakhs = models.DecimalField(max_digits=10, decimal_places=2)
    site_address = models.TextField()
    selected_licenses = models.ManyToManyField(LicenseType, related_name='applications')
    supporting_documents = models.ManyToManyField(
        'grievances.DocumentItem',
        blank=True,
        related_name='applications',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    total_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_paid = models.BooleanField(default=False)
    declaration_accepted = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.tracking_id:
            self.tracking_id = f"CAF-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.tracking_id} - {self.project_title}"

    def recalculate_total_fee(self):
        total = sum(lic.statutory_fee for lic in self.selected_licenses.all())
        self.total_fee = total
        self.save(update_fields=['total_fee'])
        return total


class DepartmentSubApplication(models.Model):
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('query_raised', 'Query Raised'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    caf = models.ForeignKey(CommonApplication, on_delete=models.CASCADE, related_name='sub_applications')
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='sub_applications')
    license_type = models.ForeignKey(LicenseType, on_delete=models.CASCADE)
    sub_tracking_id = models.CharField(max_length=32, unique=True, editable=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    sla_due_date = models.DateField()
    reviewed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_subapps',
    )
    officer_remarks = models.TextField(blank=True)
    applicant_reply = models.TextField(blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sla_due_date', '-created_at']
        unique_together = ('caf', 'license_type')

    def save(self, *args, **kwargs):
        if not self.sub_tracking_id:
            self.sub_tracking_id = f"NOC-{uuid.uuid4().hex[:8].upper()}"
        if not self.sla_due_date:
            days = self.license_type.sla_days if self.license_type_id else 15
            self.sla_due_date = timezone.localdate() + timedelta(days=days)
        super().save(*args, **kwargs)

    @property
    def is_sla_overdue(self):
        if self.status in ('approved', 'rejected'):
            return False
        return timezone.localdate() > self.sla_due_date

    def __str__(self):
        return f"{self.sub_tracking_id} ({self.license_type.code})"
