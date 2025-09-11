from telegram import Update
from telegram.ext import ContextTypes

# Optional: обробник змін статусу в чаті
async def chat_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # You can react to members joining/leaving if needed
    # For now, просто логування або невелика відповідь боту
    pass
