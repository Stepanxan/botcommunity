# /home/user/Work/BotOneCommunity/tgmoderator/botapp/utils/formatters.py
import re
from typing import Optional, Dict, Any


def format_welcome_message(template: str, user, rules: str = "", instruction: str = "") -> str:
    """Форматує привітальне повідомлення підставляючи змінні"""

    # Словник змінних для підстановки
    variables = {
        'first_name': escape_markdown(user.first_name or ""),
        'last_name': escape_markdown(user.last_name or ""),
        'username': escape_markdown(user.username or ""),
        'full_name': escape_markdown(get_user_full_name(user)),
        'rules': format_text_block(rules),
        'instruction': format_text_block(instruction),
    }

    # Підставляємо змінні в шаблон
    formatted_message = template
    for var_name, var_value in variables.items():
        formatted_message = formatted_message.replace(f"{{{var_name}}}", var_value)

    return formatted_message


def get_user_full_name(user) -> str:
    """Отримує повне ім'я користувача"""
    if user.last_name:
        return f"{user.first_name} {user.last_name}"
    return user.first_name or ""


def escape_markdown(text: str) -> str:
    """Екранує спеціальні символи для Markdown"""
    if not text:
        return ""

    # Символи які потрібно екранувати в Telegram Markdown
    escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']

    for char in escape_chars:
        text = text.replace(char, f'\\{char}')

    return text


def format_text_block(text: str) -> str:
    """Форматує текстовий блок для кращого відображення"""
    if not text:
        return ""

    # Очищуємо зайві пробіли та переноси
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    return '\n'.join(lines)


def format_user_mention(user_id: int, name: str) -> str:
    """Створює згадку користувача"""
    return f"[{escape_markdown(name)}](tg://user?id={user_id})"


def format_username_mention(username: str) -> str:
    """Створює згадку по username"""
    if username.startswith('@'):
        return f"@{escape_markdown(username[1:])}"
    return f"@{escape_markdown(username)}"


def format_chat_link(chat_id: int, chat_title: str) -> str:
    """Створює посилання на чат"""
    return f"[{escape_markdown(chat_title)}](https://t.me/c/{abs(chat_id)}/1)"


def format_time_duration(minutes: int) -> str:
    """Форматує час в читабельному вигляді"""
    if minutes < 60:
        return f"{minutes} хв."
    elif minutes < 1440:  # менше дня
        hours = minutes // 60
        remaining_minutes = minutes % 60
        if remaining_minutes == 0:
            return f"{hours} год."
        return f"{hours} год. {remaining_minutes} хв."
    else:  # дні
        days = minutes // 1440
        remaining_hours = (minutes % 1440) // 60
        if remaining_hours == 0:
            return f"{days} д."
        return f"{days} д. {remaining_hours} год."


def format_action_description(action: str) -> str:
    """Повертає опис дії українською"""
    action_descriptions = {
        'join': '👋 Приєднався до чату',
        'left': '👋 Покинув чат',
        'warn': '⚠️ Отримав попередження',
        'delete': '🗑️ Повідомлення видалено',
        'restrict': '🔇 Обмежений у правах',
        'ban': '🚫 Заблокований',
        'unban': '✅ Розблокований',
        'approve': '👍 Схвалений адміністратором',
        'kick': '👢 Виключений з чату',
        'mute': '🔕 Заглушений',
        'unmute': '🔊 Розглушений',
    }

    return action_descriptions.get(action, f"❓ {action}")


def format_user_stats(stats: Dict[str, Any]) -> str:
    """Форматує статистику користувача"""
    if not stats:
        return "❌ Статистика недоступна"

    text_parts = [
        f"📊 **Статистика користувача:**",
        f"💬 Повідомлень: {stats.get('message_count', 0)}",
        f"⚠️ Попереджень: {stats.get('warning_count', 0)}",
        f"📅 Приєднався: {stats.get('joined_at', 'Невідомо')}",
        f"🕐 Остання активність: {stats.get('last_activity', 'Невідомо')}",
        f"👤 Статус: {stats.get('status', 'Невідомий')}",
    ]

    # Додаємо спеціальні статуси
    special_statuses = []
    if stats.get('is_approved'):
        special_statuses.append("✅ Схвалений")
    if stats.get('is_restricted'):
        special_statuses.append("🔒 Обмежений")
    if stats.get('is_banned'):
        special_statuses.append("🚫 Заблокований")

    if special_statuses:
        text_parts.append(f"🏷️ Додаткові статуси: {', '.join(special_statuses)}")

    return "\n".join(text_parts)


def format_moderation_log_entry(log_entry) -> str:
    """Форматує запис лога модерації"""
    user_name = log_entry.username or log_entry.first_name or f"ID:{log_entry.user_id}"
    action_desc = format_action_description(log_entry.action)
    time_str = log_entry.created_at.strftime("%d.%m.%Y %H:%M")

    text = f"{action_desc}\n👤 {escape_markdown(user_name)}\n🕐 {time_str}"

    if log_entry.reason:
        text += f"\n📝 {escape_markdown(log_entry.reason)}"

    if log_entry.admin_username:
        text += f"\n👨‍💼 Адмін: @{escape_markdown(log_entry.admin_username)}"

    return text


def format_chat_stats(stats: Dict[str, Any]) -> str:
    """Форматує статистику чату"""
    text_parts = [
        f"📊 **Статистика чату:**",
        f"👥 Всього учасників: {stats.get('total', 0)}",
        f"✅ Активних: {stats.get('active', 0)}",
        f"🔒 Обмежених: {stats.get('restricted', 0)}",
        f"🚫 Заблокованих: {stats.get('banned', 0)}",
    ]

    if stats.get('pending_approval', 0) > 0:
        text_parts.append(f"⏳ Очікують схвалення: {stats.get('pending_approval')}")

    return "\n".join(text_parts)


def truncate_text(text: str, max_length: int = 100) -> str:
    """Обрізає текст до вказаної довжини"""
    if not text or len(text) <= max_length:
        return text

    return text[:max_length - 3] + "..."


def format_config_info(config) -> str:
    """Форматує інформацію про конфігурацію"""
    status = "🟢 Активна" if config.is_active else "🔴 Неактивна"

    text_parts = [
        f"⚙️ **Конфігурація:** {escape_markdown(config.name)}",
        f"📊 **Статус:** {status}",
        f"👋 **Привітання:** {'✅ Увімкнено' if config.welcome_enabled else '❌ Вимкнено'}",
        f"🔐 **Схвалення:** {'✅ Потрібне' if config.require_approval else '❌ Не потрібне'}",
    ]

    if config.delete_welcome_after_minutes > 0:
        duration = format_time_duration(config.delete_welcome_after_minutes)
        text_parts.append(f"⏰ **Видалення привітання:** через {duration}")

    if config.restrict_new_members:
        duration = format_time_duration(config.restriction_time_minutes)
        text_parts.append(f"🔒 **Обмеження новачків:** на {duration}")

    return "\n".join(text_parts)


def clean_text_for_logging(text: str, max_length: int = 200) -> str:
    """Очищує текст для логування (видаляє спеціальні символи та обрізає)"""
    if not text:
        return ""

    # Видаляємо керуючі символи та зайві пробіли
    cleaned = re.sub(r'\s+', ' ', text.strip())

    # Видаляємо небезпечні символи
    cleaned = re.sub(r'[^\w\s\-.,!?()@#$%^&*+=<>:;/"\'\\]', '', cleaned)

    return truncate_text(cleaned, max_length)