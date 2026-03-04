from rest_framework import serializers


class OptionalFloatField(serializers.FloatField):
    def to_internal_value(self, data):
        if data in ("", None):
            return None
        return super().to_internal_value(data)


class OptionalDateField(serializers.DateField):
    def to_internal_value(self, value):
        if value in ("", None):
            return None
        return super().to_internal_value(value)


class FinancialSimulationSerializer(serializers.Serializer):

    monthlyIncome = serializers.FloatField(required=False, allow_null=True, min_value=0)

    rent = serializers.FloatField(required=False, allow_null=True, min_value=0)
    utilities = serializers.FloatField(required=False, allow_null=True, min_value=0)
    subscriptionsInsurance = serializers.FloatField(required=False, allow_null=True, min_value=0)

    existingLoans = serializers.FloatField(required=False, allow_null=True, min_value=0)
    variableExpenses = serializers.FloatField(required=False, allow_null=True, min_value=0)
    currentSavings = serializers.FloatField(required=False, allow_null=True, min_value=0)
    dependents = serializers.IntegerField(required=False, allow_null=True, min_value=0)

    HOUSEHOLD_CHOICES = [
        ("all_or_most", "All or Most of It"),
        ("half", "About Half"),
        ("small_part", "A Small Part"),
        ("not_applicable", "Not Applicable"),
    ]

    incomeStability_CHOICES = [
        ("very_stable", "Very Stable"),
        ("mostly_stable", "Mostly Stable"),
        ("sometimes_changes", "Sometimes Changes"),
        ("unpredictable", "Unpredictable"),
    ]

    riskTolerance_CHOICES = [
        ("safety", "I Prefer Safety"),
        ("balanced", "Balanced"),
        ("risk_ok", "I'm Okay With Risk"),
    ]

    householdResponsibilityLevel = serializers.ChoiceField(
        choices=HOUSEHOLD_CHOICES,
        required=False,
        allow_null=True,
    )
    incomeStability = serializers.ChoiceField(
        choices=incomeStability_CHOICES,
        required=False,
        allow_null=True,
    )
    riskTolerance = serializers.ChoiceField(
        choices=riskTolerance_CHOICES,
        required=False,
        allow_null=True,
    )

    purchaseAmount = serializers.FloatField(required=False, allow_null=True, min_value=0)
    paymentType = serializers.ChoiceField(
        choices=[("full", "Full"), ("loan", "Loan")],
        required=False,
        allow_null=True,
    )

    loanDuration = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    interestRate = serializers.FloatField(required=False, allow_null=True, min_value=0)

    planName = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=120,
    )
    targetAmount = OptionalFloatField(
        required=False,
        allow_null=True,
        min_value=0,
    )
    targetDate = OptionalDateField(
        required=False,
        allow_null=True,
        input_formats=["%d/%m/%Y", "%Y-%m-%d"],
    )
    goalDescription = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=500,
    )

    def validate(self, data):
        if data.get("paymentType") == "loan":
            if "loanDuration" not in data or data.get("loanDuration") in (None, ""):
                data["loanDuration"] = 0
            if "interestRate" not in data or data.get("interestRate") in (None, ""):
                data["interestRate"] = 0
        return data
