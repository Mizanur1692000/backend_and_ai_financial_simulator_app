from django.conf import settings
from django.core.mail import send_mail

from .models import OTPVerification


def send_otp_email(email: str, code: str, subject: str = "Your OTP Verification Code") -> None:
    """
    Send the OTP code to the given email address.
    Uses SMTP when EMAIL_HOST_USER/PASSWORD are set in .env, otherwise prints to console.
    """
    expiry = OTPVerification.OTP_EXPIRY_MINUTES
    send_mail(
        subject=subject,
        message=(
            f"Hello,\n\n"
            f"Your 6-digit OTP verification code is:\n\n"
            f"  {code}\n\n"
            f"This code expires in {expiry} minutes.\n"
            f"If you did not request this, please ignore this email.\n\n"
            f"— Auth Backend"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
