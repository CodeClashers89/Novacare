from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Doctor, DoctorAvailability, Appointment

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('role', 'phone', 'address', 'date_of_birth')}),
    )
    list_display = ['username', 'email', 'role', 'first_name', 'last_name']
    list_filter = ['role', 'is_staff']

admin.site.register(User, CustomUserAdmin)
admin.site.register(Doctor)
admin.site.register(DoctorAvailability)
admin.site.register(Appointment)