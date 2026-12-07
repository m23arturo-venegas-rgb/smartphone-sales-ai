"""El dashboard se ejecuta sin navegador (AppTest) y consume la API de prueba en memoria."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted((ROOT / "frontend" / "views").glob("*.py"))


class _Resp:
    def __init__(self, r):
        self.status_code, self._r, self.text = r.status_code, r, r.text

    def json(self):
        return self._r.json()


@pytest.fixture()
def wired(api_client, monkeypatch):
    import frontend.components.api_client as client

    def fake_request(method, url, headers=None, timeout=None, **kw):
        path = url.replace(client.API_BASE_URL, "")
        return _Resp(api_client.request(method, path, headers=headers, **kw))

    monkeypatch.setattr(client.requests, "request", fake_request)
    client.get.clear()
    return client


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_page_renders_without_exceptions(wired, page):
    at = AppTest.from_file(str(page), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    if page.stem == "6_Contexto_de_mercado":
        # Página con datos reales de IDC: no lleva la etiqueta de demostración, sí la aclaración de envíos.
        assert not any("demostración" in c.value.lower() for c in at.caption)
        assert any("envíos de fabricantes" in i.value for i in at.info)
    else:
        assert any("demostración" in c.value.lower() for c in at.caption)  # etiqueta de datos de demostración


def test_forecast_page_submits_to_api(wired):
    at = AppTest.from_file(str(ROOT / "frontend" / "views" / "4_Pronóstico.py"), default_timeout=60).run()
    at.button[0].click().run()
    assert not at.exception and not at.error
    assert len(at.metric) == 3
