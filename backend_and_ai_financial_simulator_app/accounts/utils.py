from django.conf import settings
from django.core.mail import send_mail

from .models import OTPVerification


def send_otp_email(email: str, code: str) -> None:
    """
    Send the OTP code to the given email address.
    In development (DEBUG=True), prints to the runserver terminal.
    In production, configure SMTP credentials in .env.
    """
    expiry = OTPVerification.OTP_EXPIRY_MINUTES
    send_mail(
        subject="Your OTP Verification Code",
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
