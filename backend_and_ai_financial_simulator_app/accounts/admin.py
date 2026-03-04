from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import FinancialProfile, OTPVerification

User = get_user_model()


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ["email", "username", "is_staff", "is_active", "date_joined"]
    list_filter = ["is_staff", "is_active", "date_joined"]
    search_fields = ["email", "username"]
    ordering = ["-date_joined"]


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):
    list_display = ["user", "code", "created_at", "is_used", "is_expired"]
    list_filter = ["is_used", "created_at"]
    search_fields = ["user__email"]
    readonly_fields = ["code", "created_at", "is_used"]
    ordering = ["-created_at"]


@admin.register(FinancialProfile)
class FinancialProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "monthly_income", "current_savings", "risk_tolerance", "updated_at"]
    list_filter = ["risk_tolerance", "income_stability", "payment_type"]
    search_fields = ["user__email", "user__username"]
    ordering = ["-updated_at"]
