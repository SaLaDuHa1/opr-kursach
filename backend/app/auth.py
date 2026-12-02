"""Простая авторизация одного пользователя (токен в памяти)."""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Учётные данные (см. README)
AUTH_USERNAME = "admin"
AUTH_PASSWORD = "opr2026"

_active_tokens: set[str] = set()
_bearer = HTTPBearer(auto_error=False)


def verify_credentials(username: str, password: str) -> bool:
    return username == AUTH_USERNAME and password == AUTH_PASSWORD


def issue_token() -> str:
    token = secrets.token_urlsafe(32)
    _active_tokens.add(token)
    return token


def revoke_token(token: str) -> None:
    _active_tokens.discard(token)


def is_token_valid(token: str) -> bool:
    return token in _active_tokens


def require_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    if creds is None or not is_token_valid(creds.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется вход в систему",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return creds.credentials
