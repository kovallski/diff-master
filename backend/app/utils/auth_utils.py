"""Утилиты для работы с аутентификацией"""
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from config import settings
from models.user import User

# Фиктивный UUID для использования когда аутентификация отключена
DUMMY_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


async def ensure_dummy_user(session: AsyncSession) -> uuid.UUID:
    """Обеспечивает существование dummy пользователя в БД. Возвращает его UUID."""
    if not settings.DISABLE_AUTH:
        raise ValueError("ensure_dummy_user should only be called when DISABLE_AUTH is True")
    
    # Проверяем, существует ли пользователь
    result = await session.execute(
        select(User).where(User.id == DUMMY_USER_ID)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        # Создаем dummy пользователя
        dummy_user = User(
            id=DUMMY_USER_ID,
            email="dummy@system.local",
            hashed_password="",  # Пустой пароль, так как аутентификация отключена
            is_active=True,
            is_superuser=False,
            is_verified=True
        )
        session.add(dummy_user)
        await session.flush()
    
    return DUMMY_USER_ID


def get_user_id() -> uuid.UUID:
    """Возвращает user_id. Если аутентификация отключена, возвращает фиктивный UUID."""
    if settings.DISABLE_AUTH:
        return DUMMY_USER_ID
    # Если аутентификация включена, должна быть зависимость от current_active_user
    # Но так как мы удаляем аутентификацию, это не будет использоваться
    return DUMMY_USER_ID

