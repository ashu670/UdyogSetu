from django.contrib import admin
from .models import DocumentItem, FeeReceipt, GrievanceTicket

@admin.register(DocumentItem)
class DocumentItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'doc_type', 'owner', 'enterprise', 'created_at')
    list_filter = ('doc_type',)
    search_fields = ('title', 'owner__username')

@admin.register(FeeReceipt)
class FeeReceiptAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'caf', 'paid_by', 'amount', 'payment_mode', 'paid_at')
    list_filter = ('payment_mode',)
    search_fields = ('receipt_number', 'caf__tracking_id')

@admin.register(GrievanceTicket)
class GrievanceTicketAdmin(admin.ModelAdmin):
    list_display = ('ticket_id', 'subject', 'category', 'submitted_by', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('ticket_id', 'subject', 'submitted_by__username')
