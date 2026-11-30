from django import forms
from accounts.models import EnterpriseProfile
from grievances.models import DocumentItem
from udyogsetu.mixins import BootstrapFormMixin
from .models import CommonApplication, DepartmentSubApplication, LicenseType


class LicenseWizardForm(BootstrapFormMixin, forms.Form):
    sector = forms.ChoiceField(choices=EnterpriseProfile.SECTOR_CHOICES)
    pollution_category = forms.ChoiceField(choices=EnterpriseProfile.POLLUTION_CHOICES)
    workforce_count = forms.IntegerField(min_value=1, initial=15)


class CommonApplicationForm(BootstrapFormMixin, forms.ModelForm):
    selected_licenses = forms.ModelMultipleChoiceField(
        queryset=LicenseType.objects.select_related('department').all(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label='Select Required Clearances / NOCs',
    )
    supporting_documents = forms.ModelMultipleChoiceField(
        queryset=DocumentItem.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Attach Documents from Vault',
    )

    class Meta:
        model = CommonApplication
        fields = (
            'enterprise', 'project_title', 'project_investment_lakhs',
            'site_address', 'selected_licenses', 'supporting_documents',
            'declaration_accepted',
        )
        widgets = {
            'site_address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['enterprise'].queryset = EnterpriseProfile.objects.filter(owner=user)
            self.fields['supporting_documents'].queryset = DocumentItem.objects.filter(owner=user)


class OfficerReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DepartmentSubApplication
        fields = ('status', 'officer_remarks')
        widgets = {
            'officer_remarks': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Enter review notes, query details, or approval conditions...'}),
        }

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get('status')
        remarks = (cleaned.get('officer_remarks') or '').strip()
        if status in ('query_raised', 'rejected') and not remarks:
            raise forms.ValidationError('Remarks are required when raising a query or rejecting an application.')
        return cleaned


class ApplicantQueryReplyForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DepartmentSubApplication
        fields = ('applicant_reply',)
        widgets = {
            'applicant_reply': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Provide clarification response for the department officer...'}),
        }


class LicenseRuleForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = LicenseType
        fields = (
            'department', 'name', 'code', 'stage', 'applicable_sectors',
            'applicable_pollution', 'min_workforce', 'sla_days',
            'statutory_fee', 'compliance_frequency_days', 'description',
        )
        widgets = {'description': forms.Textarea(attrs={'rows': 2})}

