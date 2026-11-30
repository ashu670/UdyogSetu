from django import forms
from accounts.models import EnterpriseProfile
from udyogsetu.mixins import BootstrapFormMixin
from .models import GovernmentScheme, SchemeApplication


class GovernmentSchemeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = GovernmentScheme
        fields = (
            'name', 'ministry', 'level', 'target_msme_categories',
            'target_sectors', 'max_investment_lakhs', 'benefit_summary',
            'description', 'is_active',
        )
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class SchemeApplicationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SchemeApplication
        fields = ('enterprise', 'scheme', 'requested_amount_lakhs', 'bank_account_last4', 'project_justification')
        widgets = {
            'project_justification': forms.Textarea(attrs={'rows': 3}),
            'bank_account_last4': forms.TextInput(attrs={'maxlength': 4, 'placeholder': '4 digits'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['enterprise'].queryset = EnterpriseProfile.objects.filter(owner=user)
        self.fields['scheme'].queryset = GovernmentScheme.objects.filter(is_active=True)


class SchemeReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SchemeApplication
        fields = ('status', 'reviewer_notes')
        widgets = {'reviewer_notes': forms.Textarea(attrs={'rows': 3})}

