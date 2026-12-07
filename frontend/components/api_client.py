"""Cliente HTTP de la API. El frontend NO calcula pronósticos: todo pasa por FastAPI."""

from __future__ import annotations

import os
from typing import Any

import requests
import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = 30


class APIError(RuntimeError):
    def __init__(self, status: int, detail: Any):
        super().__init__(f"{status}: {detail}")
        self.status = status
        self.detail = detail


def _headers(write: bool) -> dict[str, str]:
    # La API key vive solo en el servidor de Streamlit (variable de entorno); nunca se envía al navegador.
    key = os.getenv("API_KEY", "")
    return {"X-API-Key": key} if write and key else {}


def _request(method: str, path: str, write: bool = False, **kwargs) -> Any:
    try:
        r = requests.request(method, f"{API_BASE_URL}{path}", headers=_headers(write), timeout=TIMEOUT, **kwargs)
    except requests.RequestException as exc:
        raise APIError(0, f"No se pudo conectar con la API en {API_BASE_URL}") from exc
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        raise APIError(r.status_code, detail)
    return r.json()


@st.cache_data(ttl=60, show_spinner=False)
def get(path: str, params: tuple[tuple[str, Any], ...] = ()) -> Any:
    return _request("GET", path, params={k: v for k, v in params if v not in (None, "")})


def post(path: str, payload: dict) -> Any:
    return _request("POST", path, write=True, json=payload)


def fetch_sales(**params) -> dict:
    return get("/sales", tuple(sorted({**params, "limit": 20000}.items())))
