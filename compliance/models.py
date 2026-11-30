from datetime import timedelta
from django.db import models
from django.utils import timezone


class ComplianceTask(models.Model):
    FREQUENCY_CHOICES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annual', 'Annual'),
        ('one_time', 'One-Time'),
    ]

    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('due_soon', 'Due Soon'),
        ('overdue', 'Overdue'),
        ('completed', 'Completed'),
    ]

    enterprise = models.ForeignKey(
        'accounts.EnterpriseProfile',
        on_delete=models.CASCADE,
        related_name='compliance_tasks',
    )
    sub_application = models.ForeignKey(
        'approvals.DepartmentSubApplication',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='compliance_tasks',
    )
    title = models.CharField(max_length=200)
    authority = models.CharField(max_length=140)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='annual')
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
    proof_file = models.FileField(upload_to='compliance_proofs/', null=True, blank=True)
    notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['due_date', '-created_at']

    def sync_status(self):
        if self.status == 'completed':
            return 'completed'
        today = timezone.localdate()
        if self.due_date < today:
            return 'overdue'
        if self.due_date <= today + timedelta(days=30):
            return 'due_soon'
        return 'upcoming'

    def save(self, *args, **kwargs):
        if self.status != 'completed':
            self.status = self.sync_status()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.enterprise.enterprise_name})"
