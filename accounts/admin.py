from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser
from .forms import CustomUserCreationForm, CustomUserChangeForm


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):

    # ==========================================
    # MODEL AND FORMS
    # ==========================================

    model = CustomUser
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm

    # ==========================================
    # USER LIST CONFIGURATION
    # ==========================================

    list_display = (
        'username',
        'email',
        'role',
        'is_staff',
        'is_active',
    )

    list_filter = (
        'role',
        'is_staff',
        'is_active',
    )

    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
    )

    ordering = ('username',)

    # ==========================================
    # EDIT EXISTING USER
    # ==========================================

    fieldsets = UserAdmin.fieldsets + (
        (
            'Extra Info',
            {
                'fields': (
                    'role',
                    'contact_number',
                    'profile_photo',
                ),
            },
        ),
    )

    # ==========================================
    # CREATE NEW USER
    # ==========================================

    add_fieldsets = (
        (
            'Account Information',
            {
                'classes': ('wide',),
                'fields': (
                    'username',
                    'email',
                    'role',
                ),
            },
        ),
        (
            'Password Configuration',
            {
                'classes': ('wide',),
                'fields': (
                    'password1',
                    'password2',
                ),
            },
        ),
    )