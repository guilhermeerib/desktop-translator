"""Configuração compartilhada dos testes.

Define o backend Qt como 'offscreen' ANTES de qualquer import do PyQt6, para
que os testes de overlay rodem sem display (CI, headless, terminal)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest


@pytest.fixture(scope="session")
def qapp():
    """QApplication única para a sessão de testes (Qt exige uma só)."""
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app
