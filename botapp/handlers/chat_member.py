from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from botapp.services import user_service, config_service

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    config = await config_service.get_active_config()

    # Відправляємо привітальне повідомлення користувачу
    welcome_text = config.greeting_template.format(
        first_name=user.first_name or "",
        last_name=user.last_name or "",
        username=user.username or "",
        full_name=f"{user.first_name} {user.last_name}" if user.last_name else user.first_name,
        rules=config.rules,
        instruction=config.instruction,
    )

    await update.message.reply_text(welcome_text, parse_mode="Markdown")

    # Додаємо користувача до БД
    chat_member = await user_service.add_or_update_member(user, config.user_chat_id)

    # Відправляємо повідомлення в адміністративний чат з кнопками
    user_info = f"👤 **Новий користувач запитує доступ:**\n\n"
    user_info += f"**Ім'я:** {user.first_name or '—'}\n"
    user_info += f"**Прізвище:** {user.last_name or '—'}\n"
    user_info += f"**Username:** @{user.username or '—'}\n"
    user_info += f"**ID:** `{user.id}`\n"
    user_info += f"**Дата запиту:** {chat_member.joined_at.strftime('%d.%m.%Y %H:%M')}"

    keyboard = [
        [
            InlineKeyboardButton("✅ Схвалити", callback_data=f"approve:{chat_member.id}"),
            InlineKeyboardButton("❌ Відхилити", callback_data=f"reject:{chat_member.id}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await context.bot.send_message(
            chat_id=config.admin_chat_id,
            text=user_info,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Помилка відправки повідомлення в адміністративний чат: {e}")

    # Повідомляємо користувачу що запит відправлено
    await update.message.reply_text(
        "📋 Ваш запит на приєднання відправлено адміністраторам. "
        "Очікуйте на схвалення.",
        parse_mode="Markdown"
    )