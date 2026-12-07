"""Autenticación por API key para endpoints que escriben datos o consumen cómputo."""

from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader

from backend.app.core.config import INSECURE_KEYS, Settings, get_settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header),
                    settings: Settings = Depends(get_settings)) -> None:
    expected = settings.api_key.get_secret_value()
    if expected in INSECURE_KEYS:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "API_KEY no configurada en el servidor; endpoint protegido deshabilitado")
    if not key or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API key inválida o ausente",
                            headers={"WWW-Authenticate": "APIKey"})
