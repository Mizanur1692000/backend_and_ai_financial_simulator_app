import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    email = models.EmailField("email address", unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email


class OTPVerification(models.Model):
    OTP_EXPIRY_MINUTES = 10

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="otp",
    )
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def __str__(self):
        return f"OTP for {self.user.email}"

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=self.OTP_EXPIRY_MINUTES)

    @classmethod
    def generate_for(cls, user):
        cls.objects.filter(user=user).delete()
        code = f"{random.randint(0, 999999):06d}"
        return cls.objects.create(user=user, code=code)


class FinancialProfile(models.Model):
    """Stores all financial data needed for AI simulation, linked to a user."""

    HOUSEHOLD_CHOICES = [
        ("all_or_most", "All or Most of It"),
        ("half", "About Half"),
        ("small_part", "A Small Part"),
        ("not_applicable", "Not Applicable"),
    ]

    INCOME_STABILITY_CHOICES = [
        ("very_stable", "Very Stable"),
        ("mostly_stable", "Mostly Stable"),
        ("sometimes_changes", "Sometimes Changes"),
        ("unpredictable", "Unpredictable"),
    ]

    RISK_TOLERANCE_CHOICES = [
        ("safety", "I Prefer Safety"),
        ("balanced", "Balanced"),
        ("risk_ok", "I'm Okay With Risk"),
    ]

    PAYMENT_TYPE_CHOICES = [
        ("full", "Full"),
        ("loan", "Loan"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="financial_profile",
    )

    # Income
    monthly_income = models.FloatField(default=0)

    # Fixed expenses
    rent = models.FloatField(default=0)
    utilities = models.FloatField(default=0)
    subscriptions_insurance = models.FloatField(default=0)

    # Other financial info
    existing_loans = models.FloatField(default=0)
    variable_expenses = models.FloatField(default=0)
    current_savings = models.FloatField(default=0)
    dependents = models.IntegerField(default=0)

    # Qualitative profile
    household_responsibility_level = models.CharField(
        max_length=20, choices=HOUSEHOLD_CHOICES, blank=True, default="",
    )
    income_stability = models.CharField(
        max_length=20, choices=INCOME_STABILITY_CHOICES, blank=True, default="",
    )
    risk_tolerance = models.CharField(
        max_length=20, choices=RISK_TOLERANCE_CHOICES, blank=True, default="",
    )

    # Purchase / loan info
    purchase_amount = models.FloatField(default=0)
    payment_type = models.CharField(
        max_length=10, choices=PAYMENT_TYPE_CHOICES, blank=True, default="full",
    )
    loan_duration = models.IntegerField(default=0)
    interest_rate = models.FloatField(default=0)

    # Goal plan
    plan_name = models.CharField(max_length=120, blank=True, default="")
    target_amount = models.FloatField(null=True, blank=True, default=None)
    target_date = models.DateField(null=True, blank=True, default=None)
    goal_description = models.CharField(max_length=500, blank=True, default="")

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Financial Profile for {self.user.email}"

    def to_simulation_data(self):
        """Convert DB fields to the dict format expected by calculator/AI engine."""
        data = {
            "monthlyIncome": self.monthly_income,
            "rent": self.rent,
            "utilities": self.utilities,
            "subscriptionsInsurance": self.subscriptions_insurance,
            "existingLoans": self.existing_loans,
            "variableExpenses": self.variable_expenses,
            "currentSavings": self.current_savings,
            "dependents": self.dependents,
            "purchaseAmount": self.purchase_amount,
            "paymentType": self.payment_type or "full",
            "loanDuration": self.loan_duration,
            "interestRate": self.interest_rate,
        }
        if self.household_responsibility_level:
            data["householdResponsibilityLevel"] = self.household_responsibility_level
        if self.income_stability:
            data["incomeStability"] = self.income_stability
        if self.risk_tolerance:
            data["riskTolerance"] = self.risk_tolerance
        if self.plan_name:
            data["planName"] = self.plan_name
        if self.target_amount is not None:
            data["targetAmount"] = self.target_amount
        if self.target_date is not None:
            data["targetDate"] = self.target_date
        if self.goal_description:
            data["goalDescription"] = self.goal_description
        return data
