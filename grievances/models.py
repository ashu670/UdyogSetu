import uuid
from django.contrib.auth.models import User
from django.db import models


class DocumentItem(models.Model):
    DOC_TYPE_CHOICES = [
        ('pan_kyb', 'PAN / KYB Proof'),
        ('land_deed', 'Land / Lease Agreement'),
        ('site_plan', 'Factory Layout / Site Plan'),
        ('pollution_report', 'Project / Pollution Report'),
        ('other', 'Other Supporting Document'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    enterprise = models.ForeignKey(
        'accounts.EnterpriseProfile',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='documents',
    )
    title = models.CharField(max_length=160)
    doc_type = models.CharField(max_length=30, choices=DOC_TYPE_CHOICES, default='other')
    file = models.FileField(upload_to='vault_documents/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.get_doc_type_display()})"


class FeeReceipt(models.Model):
    PAYMENT_MODES = [
        ('upi', 'UPI (Simulated)'),
        ('netbanking', 'NetBanking (Simulated)'),
        ('challan', 'Treasury e-Challan (Simulated)'),
    ]

    receipt_number = models.CharField(max_length=30, unique=True, editable=False)
    caf = models.OneToOneField(
        'approvals.CommonApplication',
        on_delete=models.CASCADE,
        related_name='receipt',
    )
    paid_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='fee_receipts')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODES, default='upi')
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-paid_at']

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = f"RCP-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.receipt_number} - Rs. {self.amount}"


class GrievanceTicket(models.Model):
    CATEGORY_CHOICES = [
        ('sla_delay', 'SLA Delay'),
        ('document_query', 'Document Clarification'),
        ('fee_issue', 'Fee / Payment Issue'),
        ('scheme_help', 'Subsidy / Scheme Assistance'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    ]

    ticket_id = models.CharField(max_length=24, unique=True, editable=False)
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='grievances')
    caf = models.ForeignKey(
        'approvals.CommonApplication',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='grievances',
    )
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, default='sla_delay')
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            self.ticket_id = f"GRV-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_id} - {self.subject}"
