from telegram import Update
from telegram.ext import ContextTypes
from botapp.models import ChatMember, ModerationLog
from django.utils import timezone

async def handle_approval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    print("👉 handle_approval викликано:", update.callback_query.data)
    await query.answer()  # закриває "годинник" на кнопці

    action, member_id = query.data.split(":")
    member = ChatMember.objects.filter(id=member_id).first()

    if not member:
        await query.edit_message_text("❌ Користувача не знайдено")
        return

    if action == "approve":
        member.is_approved = True
        member.is_restricted = False
        member.save(update_fields=["is_approved", "is_restricted"])

        # логування
        ModerationLog.objects.create(
            user_id=member.user_id,
            username=member.username,
            first_name=member.first_name,
            action="approve",
            chat_id=member.chat_id,
            created_at=timezone.now(),
            admin_user_id=query.from_user.id,
            admin_username=query.from_user.username,
        )

        # Повідомлення адміну
        await query.edit_message_text(f"✅ Користувач {member.display_name} схвалений!")
        print("Знайшли члена:", member)
        # Повідомлення самому користувачу
        try:
            await context.bot.send_message(
                chat_id=member.user_id,
                text="🎉 Вас схвалено! Тепер ви можете повноцінно брати участь у чаті."
            )
        except Exception as e:
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=f"⚠️ Не вдалося відправити повідомлення користувачу: {e}"
            )

    elif action == "reject":
        member.is_approved = False
        member.is_banned = True
        member.save(update_fields=["is_approved", "is_banned"])

        ModerationLog.objects.create(
            user_id=member.user_id,
            username=member.username,
            first_name=member.first_name,
            action="reject",
            chat_id=member.chat_id,
            created_at=timezone.now(),
            admin_user_id=query.from_user.id,
            admin_username=query.from_user.username,
        )

        await query.edit_message_text(f"❌ Користувач {member.display_name} відхилений")
        try:
            await context.bot.send_message(
                chat_id=member.user_id,
                text="🚫 Ваш запит на вступ було відхилено адміністратором."
            )
        except:
            pass