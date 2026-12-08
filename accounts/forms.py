from django import forms
from django.contrib.auth.forms import (
    UserCreationForm,
    UserChangeForm,
)
from django.db.models import Value
from django.db.models.functions import Lower

from .models import CustomUser


# ==========================================
# USERNAME VALIDATION
# ==========================================

class UniqueUsernameMixin:

    def clean_username(self):

        username = self.cleaned_data['username']

        users = CustomUser.objects.annotate(
            normalized_username=Lower('username')
        ).filter(
            normalized_username=Lower(Value(username))
        )

        if self.instance.pk:
            users = users.exclude(pk=self.instance.pk)

        if users.exists():
            raise forms.ValidationError(
                'This username is already taken.'
            )

        return username


# ==========================================
# PUBLIC REGISTRATION
# ==========================================

class PublicRegistrationForm(
    UniqueUsernameMixin,
    UserCreationForm
):

    class Meta:
        model = CustomUser
        fields = ('username', 'email')

    def save(self, commit=True):

        user = super().save(commit=False)

        user.role = CustomUser.Role.COMMUTER
        user.is_staff = False
        user.is_superuser = False

        if commit:
            user.save()

        return user


# ==========================================
# ADMIN USER CREATION
# ==========================================

class CustomUserCreationForm(
    UniqueUsernameMixin,
    UserCreationForm
):

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role')


# ==========================================
# ADMIN USER MANAGEMENT
# ==========================================

class CustomUserChangeForm(
    UniqueUsernameMixin,
    UserChangeForm
):

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role')


# ==========================================
# PROFILE MANAGEMENT
# ==========================================

class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = CustomUser

        fields = (
            'first_name',
            'last_name',
            'email',
            'contact_number',
            'profile_photo',
        )

        widgets = {
            'first_name': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'last_name': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'email': forms.EmailInput(
                attrs={'class': 'form-control'}
            ),
            'contact_number': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
        }