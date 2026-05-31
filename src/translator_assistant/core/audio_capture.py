"""
Phase 2 — Captura de áudio do sistema (loopback).

Windows: pyaudiowpatch — WASAPI loopback nativo, funciona com qualquer
         saída (stereo, fone, Bluetooth, HDMI, USB).
Linux:   sounddevice — PipeWire/PulseAudio monitor source.
"""
from __future__ import annotations

import queue
import threading
from abc import ABC, abstractmethod
from typing import Callable

import numpy as np
from loguru import logger

from translator_assistant.config import config, PLATFORM

AudioCallback = Callable[[np.ndarray, int], None]
"""callback(audio_mono_float32, sample_rate)"""


class AudioCapture(ABC):
    @abstractmethod
    def start(self, callback: AudioCallback) -> None: ...
    @abstractmethod
    def stop(self) -> None: ...
    @abstractmethod
    def list_loopback_devices(self) -> list[dict]: ...


class WindowsAudioCapture(AudioCapture):
    """
    WASAPI Loopback via pyaudiowpatch.
    Captura o mix de saída do Windows — estéreo, fone ou qualquer dispositivo.
    """

    CHUNK = 1024  # frames por leitura

    def __init__(self) -> None:
        self._p = None
        self._stream = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._callback_fn: AudioCallback | None = None
        self._buffer: list[np.ndarray] = []
        self._buffer_samples = 0
        self._target_samples = int(config.audio.sample_rate * config.audio.chunk_duration_s)

    # ── Localização do dispositivo loopback ───────────────────────────────────

    def _find_loopback(self) -> dict:
        """
        Retorna info do dispositivo loopback da saída padrão.
        pyaudiowpatch expõe os dispositivos loopback diretamente.
        """
        import pyaudiowpatch as pyaudio

        self._p = pyaudio.PyAudio()

        try:
            wasapi = self._p.get_host_api_info_by_type(pyaudio.paWASAPI)
        except OSError:
            raise RuntimeError("WASAPI não disponível neste sistema")

        default_out_idx = wasapi["defaultOutputDevice"]
        default_out = self._p.get_device_info_by_index(default_out_idx)
        logger.info(f"Saída padrão: {default_out['name']}")

        # Procura o dispositivo loopback correspondente à saída padrão
        for loopback in self._p.get_loopback_device_info_generator():
            if default_out["name"] in loopback["name"]:
                logger.info(f"Loopback encontrado: {loopback['name']} "
                            f"({loopback['maxInputChannels']}ch, "
                            f"{int(loopback['defaultSampleRate'])}Hz)")
                return loopback

        # Fallback: qualquer loopback disponível
        for loopback in self._p.get_loopback_device_info_generator():
            logger.warning(f"Usando loopback alternativo: {loopback['name']}")
            return loopback

        raise RuntimeError(
            "Nenhum dispositivo loopback encontrado.\n"
            "Verifique se o áudio do Windows está funcionando e tente novamente."
        )

    # ── Start / Stop ──────────────────────────────────────────────────────────

    def start(self, callback: AudioCallback) -> None:
        import pyaudiowpatch as pyaudio

        self._callback_fn = callback
        self._running = True

        device = self._find_loopback()
        channels = device["maxInputChannels"]
        native_rate = int(device["defaultSampleRate"])
        device_idx = device["index"]

        logger.info(f"Abrindo stream: {channels}ch @ {native_rate}Hz")

        self._stream = self._p.open(
            format=pyaudio.paFloat32,
            channels=channels,
            rate=native_rate,
            input=True,
            input_device_index=device_idx,
            frames_per_buffer=self.CHUNK,
        )

        self._thread = threading.Thread(
            target=self._read_loop,
            args=(channels, native_rate),
            daemon=True,
        )
        self._thread.start()
        logger.info(f"Captura de áudio iniciada — chunks de {config.audio.chunk_duration_s}s")

    def _read_loop(self, channels: int, native_rate: int) -> None:
        """Lê do stream em loop, reamostrar para 16kHz e acumula chunks."""
        import pyaudiowpatch as pyaudio

        while self._running:
            try:
                raw = self._stream.read(self.CHUNK, exception_on_overflow=False)
            except Exception as e:
                if self._running:
                    logger.warning(f"Erro de leitura de áudio: {e}")
                continue

            # float32 raw bytes → numpy
            audio = np.frombuffer(raw, dtype=np.float32)

            # Stereo → mono (média dos canais)
            if channels > 1:
                audio = audio.reshape(-1, channels).mean(axis=1)

            # Reamostrar de native_rate → 16kHz se necessário
            if native_rate != config.audio.sample_rate:
                audio = self._resample(audio, native_rate, config.audio.sample_rate)

            self._buffer.append(audio)
            self._buffer_samples += len(audio)

            if self._buffer_samples >= self._target_samples:
                self._flush()

    def _flush(self) -> None:
        if not self._buffer or self._callback_fn is None:
            return
        audio = np.concatenate(self._buffer).astype(np.float32)
        self._buffer.clear()
        self._buffer_samples = 0
        try:
            self._callback_fn(audio, config.audio.sample_rate)
        except Exception as e:
            logger.error(f"Erro no callback de áudio: {e}")

    @staticmethod
    def _resample(audio: np.ndarray, from_rate: int, to_rate: int) -> np.ndarray:
        """Reamostragem linear simples."""
        if from_rate == to_rate:
            return audio
        ratio = to_rate / from_rate
        n_out = int(len(audio) * ratio)
        indices = np.linspace(0, len(audio) - 1, n_out)
        return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)

    def stop(self) -> None:
        self._running = False
        if self._stream:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
        if self._p:
            try:
                self._p.terminate()
            except Exception:
                pass
        logger.info("Captura de áudio parada")

    def list_loopback_devices(self) -> list[dict]:
        import pyaudiowpatch as pyaudio
        p = pyaudio.PyAudio()
        result = [
            {
                "id": d["index"],
                "name": d["name"],
                "channels": d["maxInputChannels"],
                "rate": int(d["defaultSampleRate"]),
            }
            for d in p.get_loopback_device_info_generator()
        ]
        p.terminate()
        return result


class LinuxAudioCapture(AudioCapture):
    """PipeWire/PulseAudio monitor source via sounddevice."""

    def __init__(self) -> None:
        self._stream = None
        self._running = False

    def start(self, callback: AudioCallback) -> None:
        import sounddevice as sd

        self._running = True
        device = self._find_monitor()

        def sd_callback(indata, frames, time_info, status):
            if not self._running:
                return
            mono = indata.mean(axis=1) if indata.shape[1] > 1 else indata[:, 0]
            callback(mono.copy().astype(np.float32), config.audio.sample_rate)

        self._stream = sd.InputStream(
            device=device,
            samplerate=config.audio.sample_rate,
            channels=1,
            callback=sd_callback,
            dtype="float32",
        )
        self._stream.start()

    def _find_monitor(self) -> int | None:
        import sounddevice as sd
        for i, d in enumerate(sd.query_devices()):
            if "monitor" in d["name"].lower() and d["max_input_channels"] > 0:
                logger.info(f"Monitor PulseAudio: [{i}] {d['name']}")
                return i
        logger.warning("Monitor PulseAudio não encontrado — usando entrada padrão")
        return None

    def stop(self) -> None:
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()

    def list_loopback_devices(self) -> list[dict]:
        import sounddevice as sd
        return [
            {"id": i, "name": d["name"], "channels": d["max_input_channels"]}
            for i, d in enumerate(sd.query_devices())
            if d["max_input_channels"] > 0 and "monitor" in d["name"].lower()
        ]


def get_audio_capture() -> AudioCapture:
    return WindowsAudioCapture() if PLATFORM == "Windows" else LinuxAudioCapture()
