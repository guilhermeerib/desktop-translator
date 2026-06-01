"""Testes da lógica de tradução (sem rede — os backends são mockados)."""
from translator_assistant.config import config
from translator_assistant.core.translator import Translator


def test_texto_vazio_retorna_vazio():
    assert Translator().translate("") == ""


def test_pula_quando_origem_igual_ao_alvo():
    t = Translator()
    assert t.translate("Bom dia", source="pt", target="pt") == "Bom dia"


def test_usa_backend_online(monkeypatch):
    monkeypatch.setattr(config.translation, "use_offline_first", True)
    monkeypatch.setattr(config.translation, "fallback_online", True)
    t = Translator()
    t._online_ok = True
    t._argos_loaded = False
    monkeypatch.setattr(t, "_online", lambda text, s, tg: f"[ONLINE {tg}] {text}")
    assert t.translate("Hello", source="en", target="pt") == "[ONLINE pt] Hello"


def test_prefere_offline_quando_disponivel(monkeypatch):
    monkeypatch.setattr(config.translation, "use_offline_first", True)
    t = Translator()
    t._online_ok = True
    t._argos_loaded = True
    monkeypatch.setattr(t, "_argos", lambda text, s, tg: "OFFLINE")
    monkeypatch.setattr(t, "_online", lambda text, s, tg: "ONLINE")
    assert t.translate("Hello", source="en", target="pt") == "OFFLINE"


def test_sem_backend_devolve_original(monkeypatch):
    monkeypatch.setattr(config.translation, "fallback_online", True)
    t = Translator()
    t._online_ok = False
    t._argos_loaded = False
    assert t.translate("Hello", source="en", target="pt") == "Hello"
