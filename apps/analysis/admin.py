from django.contrib import admin
from .models import AnalysisResult


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ('user', 'diabetes_risk_level', 'diabetes_score', 'thyroid_risk_level', 'thyroid_score', 'created_at')
    list_filter = ('diabetes_risk_level', 'thyroid_risk_level')
    search_fields = ('user__email',)
    ordering = ('-created_at',)
