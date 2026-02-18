"""
Risk calculation engine.

Algorithmic risk scoring — NO LLM involved here.
Results are deterministic and reproducible.

Score scale: 0-100
Risk levels:
  low:    0–34
  medium: 35–59
  high:   60–100
"""
from dataclasses import dataclass, field
from typing import Literal

RiskCategory = Literal['low', 'medium', 'high']

LOW_THRESHOLD = 35
HIGH_THRESHOLD = 60


def _score_to_level(score: float) -> RiskCategory:
    if score < LOW_THRESHOLD:
        return 'low'
    elif score < HIGH_THRESHOLD:
        return 'medium'
    return 'high'


# ---------------------------------------------------------------------------
# BMI helpers
# ---------------------------------------------------------------------------

def _bmi_score(bmi: float | None) -> tuple[float, list[str]]:
    """Return (score_contribution, [risk_factor_labels])."""
    if bmi is None:
        return 0.0, []
    factors = []
    if bmi < 18.5:
        factors.append('Недостаточная масса тела (BMI < 18.5)')
        return 5.0, factors
    elif bmi < 25.0:
        return 0.0, []
    elif bmi < 30.0:
        factors.append('Избыточная масса тела (BMI 25–30)')
        return 10.0, factors
    elif bmi < 35.0:
        factors.append('Ожирение I степени (BMI 30–35)')
        return 20.0, factors
    else:
        factors.append('Ожирение II–III степени (BMI ≥ 35)')
        return 30.0, factors


# ---------------------------------------------------------------------------
# Diabetes risk
# ---------------------------------------------------------------------------

_SUGAR_SCORE = {
    'rarely': 0,
    'sometimes': 5,
    'often': 10,
    'daily': 15,
    'multiple_daily': 20,
}

_ACTIVITY_DIABETES_SCORE = {
    'sedentary': 15,
    'light': 10,
    'moderate': 5,
    'active': 0,
    'very_active': 0,
}


@dataclass
class DiabetesRiskResult:
    score: float
    level: RiskCategory
    risk_factors: list[str] = field(default_factory=list)


def calculate_diabetes_risk(profile) -> DiabetesRiskResult:
    """
    Calculate diabetes risk score algorithmically.

    Factors:
      - BMI                 max 30 pts
      - Sugar frequency     max 20 pts
      - Physical activity   max 15 pts
      - Family history      max 10 pts
      - Age                 max  5 pts
      - Symptoms            max 15 pts
      - Chronic conditions  max 10 pts
    Total max: 105 → normalized to 100
    """
    score = 0.0
    factors = []

    # 1. BMI
    bmi = profile.bmi
    bmi_contrib, bmi_factors = _bmi_score(bmi)
    score += bmi_contrib
    factors.extend(bmi_factors)

    # 2. Sugar frequency
    sugar = getattr(profile, 'sugar_frequency', 'rarely') or 'rarely'
    sugar_contrib = _SUGAR_SCORE.get(sugar, 0)
    if sugar_contrib >= 10:
        factors.append(f'Высокое потребление сахара ({profile.get_sugar_frequency_display()})')
    score += sugar_contrib

    # 3. Physical activity
    activity = getattr(profile, 'activity_level', 'moderate') or 'moderate'
    activity_contrib = _ACTIVITY_DIABETES_SCORE.get(activity, 5)
    if activity_contrib >= 10:
        factors.append(f'Низкая физическая активность ({profile.get_activity_level_display()})')
    score += activity_contrib

    # 4. Family history
    if getattr(profile, 'family_diabetes', False):
        score += 10
        factors.append('Семейная история сахарного диабета')
    if getattr(profile, 'family_obesity', False):
        score += 3
        factors.append('Семейная история ожирения')

    # 5. Age
    age = getattr(profile, 'age', None) or 0
    if age >= 45:
        score += 5
        factors.append('Возраст ≥ 45 лет')
    elif age >= 35:
        score += 2

    # 6. Symptoms
    diabetes_symptoms = [
        ('symptom_thirst', 'Повышенная жажда'),
        ('symptom_frequent_urination', 'Частое мочеиспускание'),
        ('symptom_fatigue', 'Хроническая усталость'),
        ('symptom_blurred_vision', 'Нечёткость зрения'),
        ('symptom_slow_healing', 'Медленное заживление ран'),
    ]
    symptom_score = 0
    for attr, label in diabetes_symptoms:
        if getattr(profile, attr, False):
            symptom_score += 3
            factors.append(f'Симптом: {label}')
    score += min(symptom_score, 15)

    # 7. Chronic conditions
    if getattr(profile, 'chronic_prediabetes', False):
        score += 10
        factors.append('Предиабет в анамнезе')
    if getattr(profile, 'chronic_hypertension', False):
        score += 3
        factors.append('Артериальная гипертензия')
    if getattr(profile, 'chronic_pcos', False):
        score += 5
        factors.append('Синдром поликистозных яичников (СПКЯ)')

    # Fastfood bonus
    fastfood = getattr(profile, 'fastfood_frequency', 'never') or 'never'
    if fastfood in ('several_weekly', 'daily'):
        score += 5
        factors.append('Частое употребление фастфуда')

    # Normalize to 0-100
    score = min(round(score, 2), 100.0)

    return DiabetesRiskResult(
        score=score,
        level=_score_to_level(score),
        risk_factors=factors,
    )


# ---------------------------------------------------------------------------
# Thyroid risk
# ---------------------------------------------------------------------------

_ACTIVITY_THYROID_SCORE = {
    'sedentary': 8,
    'light': 5,
    'moderate': 2,
    'active': 0,
    'very_active': 0,
}


@dataclass
class ThyroidRiskResult:
    score: float
    level: RiskCategory
    risk_factors: list[str] = field(default_factory=list)


def calculate_thyroid_risk(profile) -> ThyroidRiskResult:
    """
    Calculate thyroid disease risk score algorithmically.

    Factors:
      - Symptoms            max 30 pts
      - Family history      max 15 pts
      - Gender              max 10 pts
      - Age                 max  5 pts
      - BMI                 max 10 pts
      - Activity            max  8 pts
      - Chronic conditions  max 10 pts
      - Diet                max  5 pts
    Total max: 93 → normalized to 100
    """
    score = 0.0
    factors = []

    # 1. Thyroid-specific symptoms
    thyroid_symptoms = [
        ('symptom_fatigue', 'Хроническая усталость', 5),
        ('symptom_weight_gain', 'Необъяснимый набор веса', 5),
        ('symptom_weight_loss', 'Необъяснимая потеря веса', 5),
        ('symptom_cold_intolerance', 'Непереносимость холода', 5),
        ('symptom_heat_intolerance', 'Непереносимость жары', 5),
        ('symptom_mood_changes', 'Изменения настроения / тревожность', 4),
        ('symptom_hair_loss', 'Выпадение волос', 4),
        ('symptom_dry_skin', 'Сухость кожи', 3),
    ]
    symptom_score = 0
    for attr, label, pts in thyroid_symptoms:
        if getattr(profile, attr, False):
            symptom_score += pts
            factors.append(f'Симптом: {label}')
    score += min(symptom_score, 30)

    # 2. Family history
    if getattr(profile, 'family_thyroid', False):
        score += 15
        factors.append('Семейная история заболеваний щитовидной железы')

    # 3. Gender (female risk ~7x higher)
    gender = getattr(profile, 'gender', '') or ''
    if gender == 'female':
        score += 10
        factors.append('Женский пол (повышенный базовый риск)')

    # 4. Age
    age = getattr(profile, 'age', None) or 0
    if age >= 60:
        score += 5
        factors.append('Возраст ≥ 60 лет')
    elif age >= 40:
        score += 2

    # 5. BMI
    bmi = profile.bmi
    if bmi is not None:
        if bmi < 18.5:
            score += 5
            factors.append('Дефицит массы тела (возможна гиперфункция ЩЖ)')
        elif bmi >= 30:
            score += 5
            factors.append('Ожирение (связано с гипофункцией ЩЖ)')

    # 6. Activity
    activity = getattr(profile, 'activity_level', 'moderate') or 'moderate'
    activity_contrib = _ACTIVITY_THYROID_SCORE.get(activity, 2)
    if activity_contrib >= 5:
        factors.append(f'Низкая физическая активность ({profile.get_activity_level_display()})')
    score += activity_contrib

    # 7. Chronic conditions
    if getattr(profile, 'chronic_thyroid_disorder', False):
        score += 10
        factors.append('Заболевание щитовидной железы в анамнезе')
    if getattr(profile, 'chronic_pcos', False):
        score += 3
        factors.append('СПКЯ (ассоциирован с дисфункцией ЩЖ)')

    # 8. Diet
    diet = getattr(profile, 'diet_type', '') or ''
    if diet == 'vegan':
        score += 3
        factors.append('Веганский рацион (риск дефицита йода/селена)')
    elif diet == 'keto':
        score += 2
        factors.append('Кето-диета (влияние на функцию ЩЖ)')

    # Normalize to 0-100
    score = min(round(score, 2), 100.0)

    return ThyroidRiskResult(
        score=score,
        level=_score_to_level(score),
        risk_factors=factors,
    )
