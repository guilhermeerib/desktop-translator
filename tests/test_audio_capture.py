"""Testes da captura de áudio.

Inclui o teste de regressão do bug: ao trocar o dispositivo de saída
(fone conectado/removido), o read() do loopback passa a falhar e a captura
deve reabrir no novo dispositivo padrão — antes ela parava em silêncio."""
import numpy as np

from translator_assistant.core import audio_capture as ac
from translator_assistant.core.audio_capture import (
    AudioCapture,
    WindowsAudioCapture,
    get_audio_capture,
)


def test_resample_muda_o_tamanho():
    out = WindowsAudioCapture._resample(np.ones(48000, dtype=np.float32), 48000, 16000)
    assert len(out) == 16000
    assert out.dtype == np.float32


def test_resample_noop_mesma_taxa():
    audio = np.arange(10, dtype=np.float32)
    assert np.array_equal(WindowsAudioCapture._resample(audio, 16000, 16000), audio)


def test_factory_retorna_audiocapture():
    assert isinstance(get_audio_capture(), AudioCapture)


class _FakeStreamMorto:
    """read() sempre falha — simula a saída de áudio removida/trocada."""

    def __init__(self):
        self.reads = 0

    def read(self, n, exception_on_overflow=False):
        self.reads += 1
        raise OSError("dispositivo de áudio indisponível")

    def stop_stream(self):
        pass

    def close(self):
        pass


def test_read_loop_reabre_apos_falhas(monkeypatch):
    """Regressão: falhas consecutivas de leitura → reabre no dispositivo atual,
    em vez de logar e seguir em loop infinito (bug do 'parou de escutar')."""
    monkeypatch.setattr(ac.time, "sleep", lambda *a, **k: None)

    cap = WindowsAudioCapture()
    cap._MAX_FAILS = 3  # acelera o teste
    cap._callback_fn = lambda audio, sr: None

    aberturas = {"n": 0}

    def fake_open():
        aberturas["n"] += 1
        cap._stream = _FakeStreamMorto()
        cap._channels = 1
        cap._native_rate = 16000
        cap._p = None
        if aberturas["n"] >= 2:  # parou após a 1ª reabertura → encerra o loop
            cap._running = False

    monkeypatch.setattr(cap, "_open_stream", fake_open)

    cap._running = True
    fake_open()        # abertura inicial (aberturas=1)
    cap._read_loop()   # falha _MAX_FAILS vezes → reabre (aberturas=2) → sai

    assert aberturas["n"] >= 2, "a captura não reabriu após falhas de leitura"


def test_flush_chama_callback_e_zera_buffer():
    cap = WindowsAudioCapture()
    recebido = {}
    cap._callback_fn = lambda audio, sr: recebido.update(n=len(audio), sr=sr)
    cap._buffer = [np.ones(100, dtype=np.float32), np.zeros(50, dtype=np.float32)]
    cap._buffer_samples = 150

    cap._flush()

    assert recebido["n"] == 150
    assert cap._buffer == []
    assert cap._buffer_samples == 0
