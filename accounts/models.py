from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.db import models

pan_validator = RegexValidator(
    regex=r'^[A-Z]{5}[0-9]{4}[A-Z]$',
    message='Enter a valid 10-character PAN (e.g., ABCDE1234F).',
)


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('applicant', 'Industrial Applicant / MSME'),
        ('officer', 'Department Nodal Officer'),
        ('admin', 'Portal Administrator'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='applicant')
    phone = models.CharField(max_length=15, blank=True)
    department = models.ForeignKey(
        'approvals.Department',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text='Assigned department for Nodal Officers.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class EnterpriseProfile(models.Model):
    ENTITY_CHOICES = [
        ('proprietorship', 'Proprietorship'),
        ('partnership', 'Partnership Firm'),
        ('llp', 'Limited Liability Partnership (LLP)'),
        ('pvt_ltd', 'Private Limited Company'),
        ('public_ltd', 'Public Limited Company'),
    ]

    MSME_CHOICES = [
        ('micro', 'Micro Enterprise'),
        ('small', 'Small Enterprise'),
        ('medium', 'Medium Enterprise'),
        ('large', 'Large / Non-MSME'),
    ]

    SECTOR_CHOICES = [
        ('manufacturing', 'General Manufacturing'),
        ('food_processing', 'Food & Agro Processing'),
        ('textiles', 'Textiles & Apparel'),
        ('it_electronics', 'IT & Electronics'),
        ('pharma_chem', 'Chemicals & Pharmaceuticals'),
        ('logistics', 'Logistics & Warehousing'),
        ('services', 'Industrial Services'),
    ]

    POLLUTION_CHOICES = [
        ('white', 'White (Non-Polluting)'),
        ('green', 'Green (Low Impact)'),
        ('orange', 'Orange (Moderate Impact)'),
        ('red', 'Red (High Impact)'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enterprises')
    enterprise_name = models.CharField(max_length=200)
    entity_type = models.CharField(max_length=20, choices=ENTITY_CHOICES, default='pvt_ltd')
    msme_category = models.CharField(max_length=20, choices=MSME_CHOICES, default='micro')
    pan_number = models.CharField(max_length=10, validators=[pan_validator])
    gstin = models.CharField(max_length=15, blank=True)
    udyam_number = models.CharField(max_length=25, blank=True)
    sector = models.CharField(max_length=30, choices=SECTOR_CHOICES, default='manufacturing')
    pollution_category = models.CharField(max_length=15, choices=POLLUTION_CHOICES, default='green')
    investment_lakhs = models.DecimalField(max_digits=10, decimal_places=2, default=25.00)
    workforce_count = models.PositiveIntegerField(default=15)
    land_area_sqm = models.PositiveIntegerField(default=500)
    state = models.CharField(max_length=80, default='Punjab')
    district = models.CharField(max_length=80)
    address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.enterprise_name} ({self.get_msme_category_display()})"
