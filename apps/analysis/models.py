from django.db import models
from apps.users.models import User


class RiskLevel(models.TextChoices):
    LOW = 'low', 'Низкий'
    MEDIUM = 'medium', 'Средний'
    HIGH = 'high', 'Высокий'


class AnalysisResult(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='analysis_results'
    )

    # Snapshot of profile at analysis time
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10)
    bmi = models.DecimalField(max_digits=5, decimal_places=1)
    activity_level = models.CharField(max_length=20)
    sugar_frequency = models.CharField(max_length=20)
    fastfood_frequency = models.CharField(max_length=20, blank=True)
    diet_type = models.CharField(max_length=20, blank=True)

    # Diabetes risk
    diabetes_score = models.DecimalField(max_digits=5, decimal_places=2)
    diabetes_risk_level = models.CharField(max_length=10, choices=RiskLevel.choices)
    diabetes_risk_factors = models.JSONField(default=list)

    # Thyroid risk
    thyroid_score = models.DecimalField(max_digits=5, decimal_places=2)
    thyroid_risk_level = models.CharField(max_length=10, choices=RiskLevel.choices)
    thyroid_risk_factors = models.JSONField(default=list)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Результат анализа'
        verbose_name_plural = 'Результаты анализов'
        ordering = ['-created_at']

    def __str__(self):
        return f'Анализ {self.user.email} — {self.created_at.strftime("%Y-%m-%d %H:%M")}'
