from telegram import Update
from telegram.ext import ContextTypes
from ..services.user_service import set_user_status
from ..services.config_service import get_admin_chat_id, get_group_invite_link
from asgiref.sync import sync_to_async
import traceback

async def approval_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("=== CALLBACK TRIGGERED ===")
    try:
        query = update.callback_query
        if not query:
            print("No callback query object!")
            return

        print("Callback from user:", query.from_user.id, query.from_user.username)
        print("Callback data:", query.data)

        await query.answer()
        data = query.data or ""
        if ":" not in data:
            await query.edit_message_text("Невідома дія.")
            print("Invalid callback_data format")
            return

        action, str_user_id = data.split(":", 1)
        try:
            telegram_id = int(str_user_id)
        except ValueError:
            await query.edit_message_text("Невірний користувач.")
            print("Invalid user_id in callback_data")
            return

        admin_chat_id = get_admin_chat_id()
        print("Admin chat id:", admin_chat_id)

        try:
            member = await context.bot.get_chat_member(chat_id=admin_chat_id, user_id=query.from_user.id)
            print("User status in chat:", member.status)
            if member.status not in ("administrator", "creator"):
                await query.answer("Тільки модератори можуть виконувати цю дію.", show_alert=True)
                print("User is NOT admin, action blocked")
                return
        except Exception as e:
            print("Error checking admin status:", e)
            await query.answer("Не вдалося перевірити права. Дія скасована.", show_alert=True)
            return

        print(f"Processing action: {action} for user {telegram_id}")

        if action == "approve":
            print(f"Setting status APPROVED for user {telegram_id}")
            await sync_to_async(set_user_status)(telegram_id=telegram_id, status="approved")

            invite = get_group_invite_link()
            print("Initial invite link from config:", invite)
            if not invite:
                try:
                    chat_inv = await context.bot.create_chat_invite_link(chat_id=admin_chat_id, member_limit=1)
                    invite = chat_inv.invite_link
                    print("Generated new invite link:", invite)
                except Exception as e:
                    print("Failed to generate invite link:", e)
                    invite = None

            try:
                text_to_user = f"Вас схвалено. Ось посилання:\n{invite}" if invite else "Вас схвалено. Зв'яжіться з модератором."
                print(f"Sending message to user {telegram_id}: {text_to_user}")
                await context.bot.send_message(chat_id=telegram_id, text=text_to_user)
            except Exception as e:
                print("Failed to send message to user:", e)

            await query.edit_message_text(f"Користувача {telegram_id} — схвалено ✅")
            print(f"User {telegram_id} approved ✅")

        elif action == "reject":
            print(f"Setting status REJECTED for user {telegram_id}")
            await sync_to_async(set_user_status)(telegram_id=telegram_id, status="rejected")
            try:
                await context.bot.send_message(chat_id=telegram_id, text="На жаль, ваш запит відхилено модератором.")
                print(f"Sent rejection message to user {telegram_id}")
            except Exception as e:
                print("Failed to send rejection message:", e)

            await query.edit_message_text(f"Користувача {telegram_id} — відхилено ❌")
            print(f"User {telegram_id} rejected ❌")

        else:
            await query.edit_message_text("Невідома дія.")
            print("Unknown action:", action)

    except Exception as e:
        print("=== ERROR in approval_callback ===")
        print(traceback.format_exc())
