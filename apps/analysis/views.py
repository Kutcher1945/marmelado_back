from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import UserProfile
from apps.recommendations.models import Recommendation
from apps.recommendations.serializers import RecommendationSerializer
from core.mistral_service import MistralService
from .models import AnalysisResult
from .serializers import AnalysisResultSerializer
from .risk_engine import calculate_diabetes_risk, calculate_thyroid_risk


class RunAnalysisView(APIView):
    """
    POST /api/analysis/run/

    Runs algorithmic risk analysis + generates Mistral recommendations.
    Returns the full analysis + recommendation object.
    """
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)

        if not profile.is_complete:
            return Response(
                {'detail': 'Профиль заполнен не полностью. Укажите возраст, пол, рост, вес и уровень активности.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # --- Algorithmic risk calculation (NO LLM) ---
        diabetes = calculate_diabetes_risk(profile)
        thyroid = calculate_thyroid_risk(profile)

        # Save analysis result
        analysis = AnalysisResult.objects.create(
            user=request.user,
            age=profile.age,
            gender=profile.gender,
            bmi=profile.bmi,
            activity_level=profile.activity_level,
            sugar_frequency=profile.sugar_frequency or '',
            fastfood_frequency=profile.fastfood_frequency or '',
            diet_type=profile.diet_type or '',
            diabetes_score=diabetes.score,
            diabetes_risk_level=diabetes.level,
            diabetes_risk_factors=diabetes.risk_factors,
            thyroid_score=thyroid.score,
            thyroid_risk_level=thyroid.level,
            thyroid_risk_factors=thyroid.risk_factors,
        )

        # --- AI recommendations via Mistral ---
        try:
            svc = MistralService()
            rec_result = svc.generate_recommendations(
                profile=profile,
                diabetes_score=float(diabetes.score),
                diabetes_level=diabetes.level,
                diabetes_factors=diabetes.risk_factors,
                thyroid_score=float(thyroid.score),
                thyroid_level=thyroid.level,
                thyroid_factors=thyroid.risk_factors,
            )
            recommendation = Recommendation.objects.create(
                analysis=analysis,
                nutrition=rec_result.nutrition,
                physical_activity=rec_result.physical_activity,
                prevention=rec_result.prevention,
                when_to_see_doctor=rec_result.when_to_see_doctor,
                raw_response=rec_result.raw_response,
            )
        except Exception as exc:
            # Don't fail the whole request if Mistral is down
            recommendation = None

        data = AnalysisResultSerializer(analysis).data
        if recommendation:
            data['recommendation'] = RecommendationSerializer(recommendation).data
        else:
            data['recommendation'] = None

        return Response(data, status=status.HTTP_201_CREATED)


class AnalysisHistoryView(generics.ListAPIView):
    """GET /api/analysis/history/"""
    serializer_class = AnalysisResultSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return AnalysisResult.objects.filter(
            user=self.request.user
        ).prefetch_related('recommendation')


class AnalysisDetailView(generics.RetrieveAPIView):
    """GET /api/analysis/<id>/"""
    serializer_class = AnalysisResultSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return AnalysisResult.objects.filter(user=self.request.user)
