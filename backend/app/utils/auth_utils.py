"""Утилиты для работы с аутентификацией"""
import uuid
from config import settings

# Фиктивный UUID для использования когда аутентификация отключена
DUMMY_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000000")


def get_user_id():
    """Возвращает user_id. Если аутентификация отключена, возвращает фиктивный UUID."""
    if settings.DISABLE_AUTH:
        return DUMMY_USER_ID
    # Если аутентификация включена, должна быть зависимость от current_active_user
    # Но так как мы удаляем аутентификацию, это не будет использоваться
    return DUMMY_USER_ID

