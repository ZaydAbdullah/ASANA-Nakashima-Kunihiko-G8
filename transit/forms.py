from django import forms
from .models import Route


class RouteSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Search route code or name (e.g., 04L, Ayala)',
        })
    )