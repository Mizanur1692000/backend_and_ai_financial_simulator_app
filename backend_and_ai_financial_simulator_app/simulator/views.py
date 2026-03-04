from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from accounts.models import FinancialProfile
from .serializers import FinancialSimulationSerializer
from .services.calculator import calculate_financial_impact
from .services.ai_engine import generate_ai_guidance


class FinancialSimulationView(GenericAPIView):
    """Run a financial simulation using the authenticated user's saved profile.

    The profile data is loaded from the database.  Any fields sent in the
    request body will override the saved values for this simulation only
    (the DB record is NOT updated).
    """

    serializer_class = FinancialSimulationSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        # Load the user's saved financial profile (auto-create if missing)
        profile, _ = FinancialProfile.objects.get_or_create(user=request.user)
        profile_data = profile.to_simulation_data()

        # Merge request body overrides on top of DB profile
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        overrides = {k: v for k, v in serializer.validated_data.items() if v is not None and v != ""}
        simulation_data = {**profile_data, **overrides}

        # Check we have at least some meaningful data
        if all(v in (None, "", 0) for v in simulation_data.values()):
            return Response(
                {"detail": "Insufficient data. Please update your financial profile first via PUT /api/auth/financial-profile/."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        calculation = calculate_financial_impact(simulation_data)

        if not calculation:
            return Response(
                {"detail": "Unable to perform calculation with provided data."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        user_profile = {
            "username": user.username,
            "email": user.email,
            "date_joined": user.date_joined.strftime("%Y-%m-%d"),
        }

        ai_guidance = generate_ai_guidance(
            simulation_data,
            calculation,
            user_profile=user_profile,
        )

        ai_guidance_text = ai_guidance.get("guidance") if isinstance(ai_guidance, dict) else str(ai_guidance)

        return Response(
            {
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
                "calculation": calculation,
                "ai_guidance": ai_guidance,
                "ai_guidance_text": ai_guidance_text,
            },
            status=status.HTTP_200_OK,
        )
