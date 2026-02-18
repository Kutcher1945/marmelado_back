from django.urls import path
from .views import RunAnalysisView, AnalysisHistoryView, AnalysisDetailView

urlpatterns = [
    path('run/', RunAnalysisView.as_view(), name='analysis-run'),
    path('history/', AnalysisHistoryView.as_view(), name='analysis-history'),
    path('<int:pk>/', AnalysisDetailView.as_view(), name='analysis-detail'),
]
