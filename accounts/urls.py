from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    FinancialProfileView,
    ForgotPasswordView,
    LogoutView,
    MeView,
    ProfileSimulationView,
    RegisterView,
    ResendOTPView,
    ResetPasswordView,
    VerifyOTPView,
)

urlpatterns = [
    # Registration (2-step: register → verify OTP)
    path("register/", RegisterView.as_view(), name="register"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify-otp"),
    path("resend-otp/", ResendOTPView.as_view(), name="resend-otp"),

    # Login / Token management
    path("login/", TokenObtainPairView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),

    # Password reset (2-step: forgot-password → reset-password)
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),

    # Profile
    path("me/", MeView.as_view(), name="me"),
    path("financial-profile/", FinancialProfileView.as_view(), name="financial-profile"),
    path("financial-profile/simulate/", ProfileSimulationView.as_view(), name="financial-profile-simulate"),
]