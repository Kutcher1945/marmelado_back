from django.db import models
from apps.analysis.models import AnalysisResult


class Recommendation(models.Model):
    analysis = models.OneToOneField(
        AnalysisResult, on_delete=models.CASCADE, related_name='recommendation'
    )

    # Structured sections from Mistral
    nutrition = models.TextField()
    physical_activity = models.TextField()
    prevention = models.TextField()
    when_to_see_doctor = models.TextField()

    # Raw response for reference
    raw_response = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Рекомендация'
        verbose_name_plural = 'Рекомендации'

    def __str__(self):
        return f'Рекомендации для анализа #{self.analysis_id}'
