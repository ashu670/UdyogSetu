from django.contrib import admin
from .models import GovernmentScheme, SchemeApplication

@admin.register(GovernmentScheme)
class GovernmentSchemeAdmin(admin.ModelAdmin):
    list_display = ('name', 'ministry', 'level', 'max_investment_lakhs', 'is_active')
    list_filter = ('level', 'is_active')
    search_fields = ('name', 'ministry')

@admin.register(SchemeApplication)
class SchemeApplicationAdmin(admin.ModelAdmin):
    list_display = ('reference_id', 'scheme', 'enterprise', 'requested_amount_lakhs', 'status', 'created_at')
    list_filter = ('status', 'scheme')
    search_fields = ('reference_id', 'enterprise__enterprise_name', 'scheme__name')
