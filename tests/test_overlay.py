"""Testes do overlay: badge de idioma, tradução abaixo da frase e histórico."""
import pytest

from translator_assistant.overlay.base_overlay import BaseOverlay


@pytest.fixture
def overlay(qapp):
    ov = BaseOverlay()
    yield ov
    ov.close()


def test_badge_e_traducao(overlay):
    overlay.update_audio("Hello everyone", "Olá a todos", "en")
    html = overlay._audio_lbl.text()
    assert "EN" in html              # badge do idioma detectado
    assert "Hello everyone" in html  # frase transcrita (original)
    assert "Olá a todos" in html     # tradução
    assert "↳" in html               # marcador da linha de tradução


def test_sem_traducao_quando_idioma_e_o_alvo(overlay):
    overlay.update_audio("Bom dia pessoal", "", "pt")
    html = overlay._audio_lbl.text()
    assert "PT" in html
    assert "Bom dia pessoal" in html
    assert "↳" not in html           # sem linha de tradução


def test_acumula_historico(overlay):
    overlay.update_audio("first line", "primeira linha", "en")
    overlay.update_audio("second line", "segunda linha", "en")
    html = overlay._audio_lbl.text()
    assert "first line" in html and "second line" in html  # nada é substituído


def test_clear_audio_limpa(overlay):
    overlay.update_audio("something", "algo", "en")
    overlay.clear_audio()
    assert overlay._audio_entries == []
