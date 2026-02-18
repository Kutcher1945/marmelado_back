from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email обязателен')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.email


class UserProfile(models.Model):
    class Gender(models.TextChoices):
        MALE = 'male', 'Мужской'
        FEMALE = 'female', 'Женский'
        OTHER = 'other', 'Другой'

    class ActivityLevel(models.TextChoices):
        SEDENTARY = 'sedentary', 'Малоподвижный'
        LIGHT = 'light', 'Лёгкая активность'
        MODERATE = 'moderate', 'Умеренная активность'
        ACTIVE = 'active', 'Высокая активность'
        VERY_ACTIVE = 'very_active', 'Очень высокая активность'

    class DietType(models.TextChoices):
        OMNIVORE = 'omnivore', 'Всеядный'
        VEGETARIAN = 'vegetarian', 'Вегетарианец'
        VEGAN = 'vegan', 'Веган'
        KETO = 'keto', 'Кето'
        OTHER = 'other', 'Другой'

    class SugarFrequency(models.TextChoices):
        RARELY = 'rarely', 'Редко (менее 1 раза в неделю)'
        SOMETIMES = 'sometimes', 'Иногда (1-3 раза в неделю)'
        OFTEN = 'often', 'Часто (4-6 раз в неделю)'
        DAILY = 'daily', 'Ежедневно'
        MULTIPLE_DAILY = 'multiple_daily', 'Несколько раз в день'

    class FastfoodFrequency(models.TextChoices):
        NEVER = 'never', 'Никогда'
        RARELY = 'rarely', 'Редко'
        WEEKLY = 'weekly', 'Еженедельно'
        SEVERAL_WEEKLY = 'several_weekly', 'Несколько раз в неделю'
        DAILY = 'daily', 'Ежедневно'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    age = models.PositiveIntegerField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    activity_level = models.CharField(
        max_length=20, choices=ActivityLevel.choices, blank=True
    )
    diet_type = models.CharField(max_length=20, choices=DietType.choices, blank=True)
    sugar_frequency = models.CharField(
        max_length=20, choices=SugarFrequency.choices, blank=True
    )
    fastfood_frequency = models.CharField(
        max_length=20, choices=FastfoodFrequency.choices, blank=True
    )

    # Family history (boolean flags)
    family_diabetes = models.BooleanField(default=False)
    family_thyroid = models.BooleanField(default=False)
    family_obesity = models.BooleanField(default=False)
    family_cardiovascular = models.BooleanField(default=False)

    # Symptoms (boolean flags)
    symptom_fatigue = models.BooleanField(default=False)
    symptom_thirst = models.BooleanField(default=False)
    symptom_frequent_urination = models.BooleanField(default=False)
    symptom_blurred_vision = models.BooleanField(default=False)
    symptom_weight_gain = models.BooleanField(default=False)
    symptom_weight_loss = models.BooleanField(default=False)
    symptom_cold_intolerance = models.BooleanField(default=False)
    symptom_heat_intolerance = models.BooleanField(default=False)
    symptom_mood_changes = models.BooleanField(default=False)
    symptom_hair_loss = models.BooleanField(default=False)
    symptom_dry_skin = models.BooleanField(default=False)
    symptom_slow_healing = models.BooleanField(default=False)

    # Chronic conditions
    chronic_hypertension = models.BooleanField(default=False)
    chronic_prediabetes = models.BooleanField(default=False)
    chronic_thyroid_disorder = models.BooleanField(default=False)
    chronic_pcos = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f'Профиль {self.user.email}'

    @property
    def bmi(self):
        """Рассчитать BMI."""
        if self.height_cm and self.weight_kg and self.height_cm > 0:
            height_m = float(self.height_cm) / 100
            return round(float(self.weight_kg) / (height_m ** 2), 1)
        return None

    @property
    def is_complete(self):
        """Проверить заполненность профиля для анализа."""
        return all([
            self.age,
            self.gender,
            self.height_cm,
            self.weight_kg,
            self.activity_level,
        ])
