from rest_framework import generics, permissions
from apps.analysis.models import AnalysisResult
from .models import Recommendation
from .serializers import RecommendationSerializer


class RecommendationDetailView(generics.RetrieveAPIView):
    """GET /api/recommendations/<analysis_id>/"""
    serializer_class = RecommendationSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        analysis_id = self.kwargs['analysis_id']
        return Recommendation.objects.select_related('analysis').get(
            analysis__id=analysis_id,
            analysis__user=self.request.user,
        )
