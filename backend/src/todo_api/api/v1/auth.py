"""Эндпоинты регистрации, входа и выхода."""

from fastapi import APIRouter, Response, status

from todo_api.api.deps import AuthServiceDep, CurrentUserDep, SettingsDep
from todo_api.api.errors import error_responses
from todo_api.core.config import Settings
from todo_api.core.security import AUTH_COOKIE_NAME
from todo_api.schemas.auth import LoginRequest, RegisterRequest, UserRead

router = APIRouter(prefix="/auth", tags=["Авторизация"])


def set_auth_cookie(response: Response, token: str, settings: Settings) -> None:
    """Положить токен сессии в cookie.

    ``HttpOnly`` скрывает токен от JavaScript, ``SameSite=Lax`` не даёт
    чужим сайтам отправлять изменяющие запросы с этой cookie.

    Args:
        response: Ответ, к которому добавляется cookie.
        token: JWT.
        settings: Настройки со сроком жизни и флагом ``Secure``.
    """
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        max_age=settings.jwt_ttl_days * 24 * 60 * 60,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def clear_auth_cookie(response: Response, settings: Settings) -> None:
    """Удалить cookie сессии с теми же атрибутами, с какими она ставилась.

    Args:
        response: Ответ, в котором удаляется cookie.
        settings: Настройки с флагом ``Secure``.
    """
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация",
    responses=error_responses(409, 422),
)
async def register(
    payload: RegisterRequest,
    response: Response,
    auth: AuthServiceDep,
    settings: SettingsDep,
) -> UserRead:
    """Создать учётную запись и сразу войти в неё.

    Args:
        payload: Email и пароль.
        response: Ответ, в который ставится cookie сессии.
        auth: Сервис авторизации.
        settings: Настройки приложения.

    Returns:
        Созданный пользователь.
    """
    user = await auth.register(payload.email, payload.password)
    set_auth_cookie(response, auth.issue_token(user), settings)
    return UserRead.model_validate(user)


@router.post("/login", summary="Вход", responses=error_responses(401, 422))
async def login(
    payload: LoginRequest,
    response: Response,
    auth: AuthServiceDep,
    settings: SettingsDep,
) -> UserRead:
    """Войти по email и паролю.

    Args:
        payload: Email и пароль.
        response: Ответ, в который ставится cookie сессии.
        auth: Сервис авторизации.
        settings: Настройки приложения.

    Returns:
        Вошедший пользователь.
    """
    user = await auth.authenticate(payload.email, payload.password)
    set_auth_cookie(response, auth.issue_token(user), settings)
    return UserRead.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Выход")
async def logout(response: Response, settings: SettingsDep) -> None:
    """Выйти из системы, удалив cookie сессии.

    Эндпоинт не требует входа: выйти можно и с истёкшей сессией.

    Args:
        response: Ответ, в котором удаляется cookie.
        settings: Настройки приложения.
    """
    clear_auth_cookie(response, settings)


@router.get("/me", summary="Текущий пользователь", responses=error_responses(401))
async def me(user: CurrentUserDep) -> UserRead:
    """Вернуть пользователя, вошедшего в систему.

    Args:
        user: Текущий пользователь.

    Returns:
        Данные пользователя.
    """
    return UserRead.model_validate(user)
