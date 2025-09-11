from ..models import BotUser
from django.conf import settings
from django.db import transaction
from asgiref.sync import sync_to_async

@sync_to_async
def get_or_create_user_from_telegram(telegram_user):
    """
    telegram_user: telegram.User-like object with id, username, first_name, last_name
    """
    obj, created = BotUser.objects.get_or_create(
        telegram_id=telegram_user.id,
        defaults={
            "username": getattr(telegram_user, "username", None),
            "first_name": getattr(telegram_user, "first_name", None),
            "last_name": getattr(telegram_user, "last_name", None),
            "status": BotUser.STATUS_PENDING,
        }
    )
    if not created:
        # update some fields if changed
        changed = False
        if obj.username != getattr(telegram_user, "username", None):
            obj.username = getattr(telegram_user, "username", None)
            changed = True
        if obj.first_name != getattr(telegram_user, "first_name", None):
            obj.first_name = getattr(telegram_user, "first_name", None)
            changed = True
        if obj.last_name != getattr(telegram_user, "last_name", None):
            obj.last_name = getattr(telegram_user, "last_name", None)
            changed = True
        if changed:
            obj.save()
    return obj, created

@transaction.atomic
def set_user_status(telegram_id: int, status: str, note: str = None):
    user = BotUser.objects.select_for_update().get(telegram_id=telegram_id)
    user.status = status
    if note is not None:
        user.note = note
    user.save()
    return user
