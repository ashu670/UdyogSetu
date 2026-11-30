from django import forms
from accounts.models import EnterpriseProfile
from udyogsetu.mixins import BootstrapFormMixin
from .models import ComplianceTask


class ComplianceTaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ComplianceTask
        fields = ('enterprise', 'title', 'authority', 'frequency', 'due_date', 'status', 'proof_file', 'notes')
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_superuser:
            self.fields['enterprise'].queryset = EnterpriseProfile.objects.filter(owner=user)

