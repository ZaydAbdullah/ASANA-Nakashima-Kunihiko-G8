from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm

from .models import CustomUser


# ==========================================
# PUBLIC REGISTRATION FORM
# ==========================================

class PublicRegistrationForm(UserCreationForm):

    class Meta:
        model = CustomUser
        fields = (
            'username',
            'email',
        )

    def save(self, commit=True):
        user = super().save(commit=False)

        # Public accounts must always be commuters.
        user.role = CustomUser.Role.COMMUTER

        # Prevent unauthorized administrative privileges.
        user.is_staff = False
        user.is_superuser = False

        if commit:
            user.save()

        return user


# ==========================================
# ADMIN USER CREATION FORM
# ==========================================

class CustomUserCreationForm(UserCreationForm):

    class Meta:
        model = CustomUser
        fields = (
            'username',
            'email',
            'role',
        )


# ==========================================
# ADMIN USER CHANGE FORM
# ==========================================

class CustomUserChangeForm(UserChangeForm):

    class Meta:
        model = CustomUser
        fields = (
            'username',
            'email',
            'role',
        )


# ==========================================
# PROFILE UPDATE FORM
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