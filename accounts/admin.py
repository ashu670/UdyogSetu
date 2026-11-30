from django.contrib import admin
from .models import UserProfile, EnterpriseProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'department', 'phone', 'created_at')
    list_filter = ('role', 'department')
    search_fields = ('user__username', 'user__email', 'phone')

@admin.register(EnterpriseProfile)
class EnterpriseProfileAdmin(admin.ModelAdmin):
    list_display = ('enterprise_name', 'owner', 'msme_category', 'sector', 'pollution_category', 'district')
    list_filter = ('msme_category', 'sector', 'pollution_category', 'state')
    search_fields = ('enterprise_name', 'pan_number', 'gstin', 'udyam_number')
