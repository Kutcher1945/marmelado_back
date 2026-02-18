"""
Mistral API integration service.

Responsibilities:
  - Generate personalized recommendations (structured)
  - Power the AI chat assistant

Constraints enforced via system prompts:
  - No diagnosis
  - No medication prescriptions
  - Always recommend professional consultation at high risk
"""
import logging
from dataclasses import dataclass

from django.conf import settings
from mistralai import Mistral

logger = logging.getLogger(__name__)

DISCLAIMER = (
    "Сервис не является медицинской диагностикой и не заменяет "
    "консультацию врача. Все рекомендации носят исключительно "
    "профилактический и информационный характер."
)

RECOMMENDATION_SYSTEM_PROMPT = """Ты — профессиональный диетолог и специалист по профилактике заболеваний.

Правила:
1. НЕ ставь диагнозы и НЕ назначай лечение или лекарства.
2. Давай КОНКРЕТНЫЕ, реалистичные профилактические рекомендации.
3. При высоком уровне риска ОБЯЗАТЕЛЬНО рекомендуй обратиться к врачу.
4. Избегай категоричных утверждений — используй формулировки «рекомендуется», «может помочь», «стоит рассмотреть».
5. Отвечай строго в указанном JSON-формате без дополнительного текста.

Формат ответа (только JSON, без markdown):
{
  "nutrition": "Рекомендации по питанию...",
  "physical_activity": "Рекомендации по физической активности...",
  "prevention": "Общие профилактические меры...",
  "when_to_see_doctor": "Когда обратиться к врачу..."
}"""

CHAT_SYSTEM_PROMPT = """Ты — AI-помощник по вопросам профилактики заболеваний эндокринной системы.

Контекст пользователя будет предоставлен в начале разговора.

Правила:
1. НЕ ставь диагнозы.
2. НЕ назначай лечение или лекарства.
3. Объясняй результаты анализов понятным языком.
4. При вопросах о серьёзных симптомах — рекомендуй обратиться к врачу.
5. Отвечай дружелюбно, чётко и по делу.
6. Используй данные профиля пользователя для персонализации ответов.

Напоминание: """ + DISCLAIMER


@dataclass
class RecommendationResult:
    nutrition: str
    physical_activity: str
    prevention: str
    when_to_see_doctor: str
    raw_response: str


class MistralService:
    def __init__(self):
        api_key = settings.MISTRAL_API_KEY
        if not api_key:
            raise ValueError("MISTRAL_API_KEY не настроен")
        self.client = Mistral(api_key=api_key)
        self.model = settings.MISTRAL_MODEL

    def generate_recommendations(
        self,
        profile,
        diabetes_score: float,
        diabetes_level: str,
        diabetes_factors: list[str],
        thyroid_score: float,
        thyroid_level: str,
        thyroid_factors: list[str],
    ) -> RecommendationResult:
        """Generate structured health recommendations via Mistral."""
        import json

        user_prompt = self._build_recommendation_prompt(
            profile, diabetes_score, diabetes_level, diabetes_factors,
            thyroid_score, thyroid_level, thyroid_factors,
        )

        try:
            response = self.client.chat.complete(
                model=self.model,
                messages=[
                    {"role": "system", "content": RECOMMENDATION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.4,
                max_tokens=1500,
            )
            raw = response.choices[0].message.content.strip()
            parsed = self._parse_recommendation_json(raw)
            return RecommendationResult(
                nutrition=parsed.get('nutrition', ''),
                physical_activity=parsed.get('physical_activity', ''),
                prevention=parsed.get('prevention', ''),
                when_to_see_doctor=parsed.get('when_to_see_doctor', ''),
                raw_response=raw,
            )
        except Exception as exc:
            logger.error("Ошибка Mistral API (recommendations): %s", exc)
            raise

    def chat(
        self,
        user_message: str,
        history: list[dict],
        profile_context: str,
    ) -> str:
        """Send a chat message and return assistant reply."""
        system_with_context = CHAT_SYSTEM_PROMPT + "\n\n" + profile_context

        messages = [{"role": "system", "content": system_with_context}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        try:
            response = self.client.chat.complete(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=800,
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            logger.error("Ошибка Mistral API (chat): %s", exc)
            raise

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_recommendation_prompt(
        self, profile, d_score, d_level, d_factors, t_score, t_level, t_factors
    ) -> str:
        bmi = profile.bmi or 'не указан'
        age = profile.age or 'не указан'

        risk_labels = {'low': 'низкий', 'medium': 'средний', 'high': 'высокий'}

        lines = [
            "Данные пользователя:",
            f"  Возраст: {age}",
            f"  Пол: {profile.get_gender_display() if profile.gender else 'не указан'}",
            f"  BMI: {bmi}",
            f"  Активность: {profile.get_activity_level_display() if profile.activity_level else 'не указана'}",
            f"  Питание: {profile.get_diet_type_display() if profile.diet_type else 'не указано'}",
            f"  Потребление сахара: {profile.get_sugar_frequency_display() if profile.sugar_frequency else 'не указано'}",
            "",
            f"Риск диабета: {risk_labels.get(d_level, d_level)} (score: {d_score:.1f}/100)",
        ]
        if d_factors:
            lines.append(f"  Факторы риска диабета: {', '.join(d_factors)}")

        lines += [
            "",
            f"Риск заболеваний щитовидной железы: {risk_labels.get(t_level, t_level)} (score: {t_score:.1f}/100)",
        ]
        if t_factors:
            lines.append(f"  Факторы риска ЩЖ: {', '.join(t_factors)}")

        lines += [
            "",
            "Составь персональные профилактические рекомендации в требуемом JSON-формате.",
        ]
        return "\n".join(lines)

    def _parse_recommendation_json(self, raw: str) -> dict:
        import json
        import re

        # Strip possible markdown code fences
        clean = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        clean = re.sub(r'\s*```$', '', clean, flags=re.MULTILINE)
        clean = clean.strip()

        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            logger.warning("Не удалось распарсить JSON от Mistral. raw=%s", raw[:200])
            return {
                'nutrition': raw,
                'physical_activity': '',
                'prevention': '',
                'when_to_see_doctor': 'Проконсультируйтесь с врачом.',
            }

    def build_profile_context(self, profile, latest_analysis=None) -> str:
        """Build a text context block for the chat system prompt."""
        lines = ["=== Профиль пользователя ==="]

        if profile.age:
            lines.append(f"Возраст: {profile.age}")
        if profile.gender:
            lines.append(f"Пол: {profile.get_gender_display()}")
        if profile.bmi:
            lines.append(f"BMI: {profile.bmi}")
        if profile.activity_level:
            lines.append(f"Активность: {profile.get_activity_level_display()}")
        if profile.diet_type:
            lines.append(f"Питание: {profile.get_diet_type_display()}")

        if latest_analysis:
            lines += [
                "",
                "=== Последний анализ рисков ===",
                f"Риск диабета: {latest_analysis.diabetes_risk_level} "
                f"(score: {latest_analysis.diabetes_score})",
                f"Риск ЩЖ: {latest_analysis.thyroid_risk_level} "
                f"(score: {latest_analysis.thyroid_score})",
            ]

        return "\n".join(lines)
