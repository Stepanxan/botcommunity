from django.conf import settings

def get_admin_chat_id() -> int:
    return getattr(settings, "ADMIN_CHAT_ID", 0)

def get_group_invite_link():
    # Optional: you can store a static invite link in env as GROUP_INVITE_LINK
    return getattr(settings, "GROUP_INVITE_LINK", None)
