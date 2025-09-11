# /home/user/Work/BotOneCommunity/tgmoderator/botapp/models.py
from django.db import models
from django.core.validators import MinLengthValidator
from django.utils import timezone


class BotConfig(models.Model):
    name = models.CharField(
        max_length=100,
        default="Main config",
        verbose_name="Назва конфігурації"
    )

    # Налаштування привітання
    greeting_template = models.TextField(
        default="""🎉 Привіт, **{first_name}**! Ласкаво просимо до нашого чату!

📋 **Короткі правила:**
{rules}

🔗 **Інструкція для новачків:**
{instruction}

Дякуємо що приєдналися до нас! ✨""",
        help_text="Доступні змінні: {first_name}, {last_name}, {username}, {full_name}, {rules}, {instruction}",
        verbose_name="Шаблон привітання"
    )

    rules = models.TextField(
        blank=True,
        default="""1. Поважайте один одного та дотримуйтесь ввічливого тону
2. Заборонена самореклама без попереднього узгодження з адміністрацією
3. Не поширюйте спам, офтоп та неякісний контент
4. Використовуйте пошук перед тим як задати питання""",
        verbose_name="Правила чату"
    )

    instruction = models.TextField(
        blank=True,
        default="""• Напишіть /start для початку роботи з ботом
• Ознайомтеся з закріпленими повідомленнями
• При питаннях звертайтеся до адміністраторів
• Корисні посилання знаходяться в описі чату""",
        verbose_name="Інструкція для новачків"
    )

    # Налаштування модерації
    require_approval = models.BooleanField(
        default=True,
        verbose_name="Потрібне схвалення для нових учасників",
        help_text="Якщо увімкнено, нові учасники потребуватимуть схвалення адміністратора"
    )

    # Чати
    admin_chat_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="ID адміністративного чату",
        help_text="Чат для сповіщень адміністраторів"
    )

    user_chat_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="ID користувацького чату",
        help_text="Основний чат де працює бот"
    )

    # Додаткові налаштування привітання
    welcome_enabled = models.BooleanField(
        default=True,
        verbose_name="Привітання увімкнено"
    )

    delete_welcome_after_minutes = models.PositiveIntegerField(
        default=0,
        verbose_name="Видалити привітання через (хвилин)",
        help_text="0 = не видаляти автоматично"
    )

    pin_welcome_message = models.BooleanField(
        default=False,
        verbose_name="Закріпити привітальне повідомлення"
    )

    restrict_new_members = models.BooleanField(
        default=False,
        verbose_name="Обмежити нових учасників",
        help_text="Тимчасово обмежити можливості нових учасників"
    )

    restriction_time_minutes = models.PositiveIntegerField(
        default=5,
        verbose_name="Час обмеження (хвилин)"
    )

    # Метадані
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Створено")
    updated_at = models.DateTimeField(default=timezone.now, verbose_name="Оновлено")
    is_active = models.BooleanField(default=True, verbose_name="Активна конфігурація")

    class Meta:
        verbose_name = "Конфігурація бота"
        verbose_name_plural = "Конфігурації бота"
        ordering = ['-is_active', '-created_at']

    def __str__(self):
        status = "🟢" if self.is_active else "🔴"
        return f"{status} {self.name}"

    def save(self, *args, **kwargs):
        # Якщо ця конфігурація стає активною, вимикаємо інші
        if self.is_active:
            BotConfig.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)


class BlacklistWord(models.Model):
    word = models.CharField(
        max_length=200,
        validators=[MinLengthValidator(2)],
        verbose_name="Заборонене слово"
    )
    active = models.BooleanField(
        default=True,
        verbose_name="Активне"
    )
    case_sensitive = models.BooleanField(
        default=False,
        verbose_name="Враховувати регістр"
    )
    is_regex = models.BooleanField(
        default=False,
        verbose_name="Регулярний вираз",
        help_text="Якщо увімкнено, слово буде оброблятися як regex-патерн"
    )
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Додано")
    created_by = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Додав"
    )

    class Meta:
        verbose_name = "Заборонене слово"
        verbose_name_plural = "Заборонені слова"
        ordering = ['word']

    def __str__(self):
        status = "🟢" if self.active else "🔴"
        regex_mark = "📝" if self.is_regex else ""
        return f"{status} {regex_mark} {self.word}"


class ModerationLog(models.Model):
    ACTION_CHOICES = [
        ('join', '➕ Приєднався'),
        ('left', '➖ Покинув чат'),
        ('join_request', '📝 Запросив доступ'),
        ('warn', '⚠️ Попередження'),
        ('reject', '👎 Відхилений адміністратором'),
        ('delete', '🗑️ Видалення повідомлення'),
        ('restrict', '🔇 Обмеження користувача'),
        ('ban', '🚫 Бан користувача'),
        ('unban', '✅ Розбан користувача'),
        ('approve', '👍 Схвалено адміністратором'),
        ('kick', '👢 Виключення з чату'),
        ('mute', '🔕 Заглушення'),
        ('unmute', '🔊 Розглушення'),
    ]

    # Інформація про користувача
    user_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="ID користувача"
    )
    username = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Username"
    )
    first_name = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Ім'я"
    )

    # Дія
    action = models.CharField(
        max_length=50,
        choices=ACTION_CHOICES,
        verbose_name="Дія"
    )
    reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="Причина"
    )
    message_text = models.TextField(
        blank=True,
        null=True,
        verbose_name="Текст повідомлення"
    )

    # Інформація про чат
    chat_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="ID чату"
    )
    chat_title = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Назва чату"
    )

    # Інформація про адміністратора (якщо дія виконана адміном)
    admin_user_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="ID адміністратора"
    )
    admin_username = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Username адміністратора"
    )

    # Додаткові дані
    extra_data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Додаткові дані"
    )

    # Метадані
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Час події"
    )

    class Meta:
        verbose_name = "Лог модерації"
        verbose_name_plural = "Логи модерації"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user_id', 'created_at']),
            models.Index(fields=['action', 'created_at']),
            models.Index(fields=['chat_id', 'created_at']),
        ]

    def __str__(self):
        user_display = self.username or self.first_name or str(self.user_id)
        return f"{self.get_action_display()} - {user_display} ({self.created_at.strftime('%d.%m.%Y %H:%M')})"

    @property
    def user_display_name(self):
        """Повертає найкраще доступне ім'я користувача"""
        if self.username:
            return f"@{self.username}"
        elif self.first_name:
            return self.first_name
        else:
            return f"ID: {self.user_id}"


class ChatMember(models.Model):
    """Модель для збереження інформації про учасників чату"""
    STATUS_CHOICES = [
        ('creator', '👑 Створювач'),
        ('administrator', '👨‍💼 Адміністратор'),
        ('member', '👤 Учасник'),
        ('restricted', '🔒 Обмежений'),
        ('left', '🚪 Покинув'),
        ('kicked', '🚫 Виключений'),
    ]

    user_id = models.BigIntegerField(verbose_name="ID користувача")
    username = models.CharField(max_length=200, blank=True, null=True, verbose_name="Username")
    first_name = models.CharField(max_length=200, verbose_name="Ім'я")
    last_name = models.CharField(max_length=200, blank=True, null=True, verbose_name="Прізвище")

    chat_id = models.BigIntegerField(verbose_name="ID чату")
    chat_title = models.CharField(max_length=200, blank=True, null=True, verbose_name="Назва чату")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='member', verbose_name="Статус")

    joined_at = models.DateTimeField(default=timezone.now, verbose_name="Дата приєднання")
    left_at = models.DateTimeField(null=True, blank=True, verbose_name="Дата виходу")
    last_activity = models.DateTimeField(auto_now=True, verbose_name="Остання активність")

    # Лічильники
    message_count = models.PositiveIntegerField(default=0, verbose_name="Кількість повідомлень")
    warning_count = models.PositiveIntegerField(default=0, verbose_name="Кількість попереджень")

    # Статус модерації
    is_approved = models.BooleanField(default=False, verbose_name="Схвалений")
    is_restricted = models.BooleanField(default=False, verbose_name="Обмежений")
    is_banned = models.BooleanField(default=False, verbose_name="Заблокований")

    class Meta:
        verbose_name = "Учасник чату"
        verbose_name_plural = "Учасники чату"
        unique_together = ['user_id', 'chat_id']
        ordering = ['-joined_at']
        indexes = [
            models.Index(fields=['user_id', 'chat_id']),
            models.Index(fields=['chat_id', 'status']),
            models.Index(fields=['joined_at']),
        ]

    def __str__(self):
        return f"{self.first_name} (@{self.username or 'no_username'}) - {self.get_status_display()}"

    @property
    def full_name(self):
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    @property
    def display_name(self):
        if self.username:
            return f"@{self.username}"
        return self.full_name
