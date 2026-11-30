import os
from django import forms
from accounts.models import EnterpriseProfile
from approvals.models import CommonApplication
from udyogsetu.mixins import BootstrapFormMixin
from .models import DocumentItem, FeeReceipt, GrievanceTicket


class DocumentItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DocumentItem
        fields = ('enterprise', 'title', 'doc_type', 'file')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['enterprise'].queryset = EnterpriseProfile.objects.filter(owner=user)

    def clean_file(self):
        f = self.cleaned_data.get('file')
        if f:
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ('.pdf', '.jpg', '.jpeg', '.png'):
                raise forms.ValidationError('Only PDF, JPG, JPEG, and PNG files are allowed.')
            if f.size > 5 * 1024 * 1024:
                raise forms.ValidationError('File size cannot exceed 5 MB.')
        return f


class FeePaymentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = FeeReceipt
        fields = ('payment_mode',)


class GrievanceTicketForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = GrievanceTicket
        fields = ('caf', 'category', 'subject', 'description')
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['caf'].queryset = CommonApplication.objects.filter(applicant=user)


class GrievanceResolutionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = GrievanceTicket
        fields = ('status', 'resolution_note')
        widgets = {'resolution_note': forms.Textarea(attrs={'rows': 3})}

