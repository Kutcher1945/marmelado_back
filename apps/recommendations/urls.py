from django.urls import path
from .views import RecommendationDetailView

urlpatterns = [
    path('<int:analysis_id>/', RecommendationDetailView.as_view(), name='recommendation-detail'),
]
