from asgiref.sync import sync_to_async
from botapp.models import ChatMember, ModerationLog
from django.utils import timezone


@sync_to_async
def add_or_update_member(user, chat_id):
    """Додає або оновлює інформацію про учасника чату"""

    try:
        member = ChatMember.objects.get(user_id=user.id, chat_id=chat_id)
        created = False
    except ChatMember.DoesNotExist:
        member = ChatMember(user_id=user.id, chat_id=chat_id, joined_at=timezone.now())
        created = True

    # Оновлюємо поля
    member.username = user.username
    member.first_name = user.first_name
    member.last_name = user.last_name
    member.status = "member"
    member.is_approved = False
    member.is_restricted = False
    member.is_banned = False
    member.last_activity = timezone.now()
    member.save()

    # Логуємо приєднання якщо це новий користувач
    if created:
        ModerationLog.objects.create(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            action="join_request",
            chat_id=chat_id,
            created_at=timezone.now()
        )

    return member



@sync_to_async
def approve_member(member_id: int):
    """Схвалює учасника"""
    try:
        member = ChatMember.objects.get(id=member_id)
        member.is_approved = True
        member.is_restricted = False
        member.save(update_fields=["is_approved", "is_restricted"])

        ModerationLog.objects.create(
            user_id=member.user_id,
            username=member.username,
            first_name=member.first_name,
            action="approve",
            chat_id=member.chat_id,
            created_at=timezone.now()
        )
        return member
    except ChatMember.DoesNotExist:
        return None


@sync_to_async
def reject_member(member_id: int):
    """Відхиляє учасника"""
    try:
        member = ChatMember.objects.get(id=member_id)
        member.is_approved = False
        member.is_banned = True
        member.save(update_fields=["is_approved", "is_banned"])

        ModerationLog.objects.create(
            user_id=member.user_id,
            username=member.username,
            first_name=member.first_name,
            action="reject",
            chat_id=member.chat_id,
            created_at=timezone.now()
        )
        return member
    except ChatMember.DoesNotExist:
        return None


@sync_to_async
def get_member_by_user_id(user_id: int, chat_id: int):
    """Отримує учасника за user_id та chat_id"""
    try:
        return ChatMember.objects.get(user_id=user_id, chat_id=chat_id)
    except ChatMember.DoesNotExist:
        return None


@sync_to_async
def get_pending_members(chat_id: int):
    """Отримує список учасників що очікують на схвалення"""
    return list(ChatMember.objects.filter(
        chat_id=chat_id,
        is_approved=False,
        is_banned=False
    ))


@sync_to_async
def get_chat_members_count(chat_id: int):
    """Отримує статистику учасників чату"""
    total = ChatMember.objects.filter(chat_id=chat_id).count()
    approved = ChatMember.objects.filter(chat_id=chat_id, is_approved=True).count()
    pending = ChatMember.objects.filter(
        chat_id=chat_id,
        is_approved=False,
        is_banned=False
    ).count()
    banned = ChatMember.objects.filter(chat_id=chat_id, is_banned=True).count()

    return {
        'total': total,
        'approved': approved,
        'pending': pending,
        'banned': banned
    }