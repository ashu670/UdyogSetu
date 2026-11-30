from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from udyogsetu.mixins import BootstrapFormMixin
from .models import EnterpriseProfile, UserProfile


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)
    phone = forms.CharField(max_length=15, required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={'role': 'applicant', 'phone': self.cleaned_data.get('phone', '')},
            )
        return user


class UserProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('phone',)


class EnterpriseProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = EnterpriseProfile
        fields = (
            'enterprise_name', 'entity_type', 'msme_category', 'pan_number',
            'gstin', 'udyam_number', 'sector', 'pollution_category',
            'investment_lakhs', 'workforce_count', 'land_area_sqm',
            'state', 'district', 'address',
        )
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'pan_number': forms.TextInput(attrs={'placeholder': 'ABCDE1234F', 'style': 'text-transform:uppercase;'}),
            'gstin': forms.TextInput(attrs={'placeholder': 'Optional 15-char GSTIN'}),
            'udyam_number': forms.TextInput(attrs={'placeholder': 'e.g., UDYAM-PB-00-0012345'}),
        }

    def clean_pan_number(self):
        return self.cleaned_data['pan_number'].strip().upper()

