from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import FinancialProfile, OTPVerification

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["username", "email", "password", "password2"]
        extra_kwargs = {
            # Disable auto UniqueValidator so our custom field validators
            # run instead — they handle inactive account re-registration.
            "email": {"validators": []},
            "username": {"validators": []},
        }

    def validate_email(self, value):
        # Block only if the existing account is already active (verified).
        # Inactive accounts are cleaned up in RegisterView before saving.
        user = User.objects.filter(email__iexact=value).first()
        if user and user.is_active:
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def validate_username(self, value):
        user = User.objects.filter(username__iexact=value).first()
        if user and user.is_active:
            raise serializers.ValidationError("A user with that username already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password": "Passwords do not match."})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        user.is_active = False
        user.save(update_fields=["is_active"])
        return user


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)

    def validate(self, attrs):
        email = attrs["email"].lower()
        code = attrs["code"]

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "No account found with this email."})

        if user.is_active:
            raise serializers.ValidationError({"email": "This account is already verified."})

        otp = OTPVerification.objects.filter(user=user).first()
        if not otp:
            raise serializers.ValidationError({"code": "No OTP found. Please request a new one."})
        if otp.is_used:
            raise serializers.ValidationError({"code": "This OTP has already been used."})
        if otp.is_expired():
            raise serializers.ValidationError({"code": "OTP has expired. Please request a new one."})
        if otp.code != code:
            raise serializers.ValidationError({"code": "Invalid OTP code."})

        attrs["user"] = user
        attrs["otp"] = otp
        return attrs


class ResendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate(self, attrs):
        email = attrs["email"].lower()
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "No account found with this email."})
        if user.is_active:
            raise serializers.ValidationError({"email": "This account is already verified."})
        attrs["email"] = email
        attrs["user"] = user
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "date_joined"]
        read_only_fields = ["id", "email", "date_joined"]


class FinancialProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialProfile
        fields = [
            "monthly_income",
            "rent", "utilities", "subscriptions_insurance",
            "existing_loans", "variable_expenses", "current_savings",
            "dependents",
            "household_responsibility_level", "income_stability", "risk_tolerance",
            "purchase_amount", "payment_type", "loan_duration", "interest_rate",
            "plan_name", "target_amount", "target_date", "goal_description",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        user = User.objects.filter(email__iexact=value, is_active=True).first()
        if not user:
            raise serializers.ValidationError("No active account found with this email.")
        return value.lower()


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password2 = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError({"new_password": "Passwords do not match."})

        try:
            validate_password(attrs["new_password"])
        except DjangoValidationError as e:
            raise serializers.ValidationError({"new_password": list(e.messages)})

        try:
            user = User.objects.get(email__iexact=attrs["email"], is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "No active account found with this email."})

        otp = OTPVerification.objects.filter(user=user).first()
        if not otp:
            raise serializers.ValidationError({"code": "No OTP found. Please request a new one."})
        if otp.is_used:
            raise serializers.ValidationError({"code": "This OTP has already been used."})
        if otp.is_expired():
            raise serializers.ValidationError({"code": "OTP has expired. Please request a new one."})
        if otp.code != attrs["code"]:
            raise serializers.ValidationError({"code": "Invalid OTP code."})

        attrs["user"] = user
        attrs["otp"] = otp
        return attrs
