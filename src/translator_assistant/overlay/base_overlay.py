"""
BaseOverlay — janela transparente, sempre no topo, click-through.
Plataformas implementam apply_invisibility() para excluir da captura.
"""
from __future__ import annotations

import html
from enum import Enum, auto

from loguru import logger
from PyQt6.QtCore import QEvent, QPoint, QRect, Qt, QTimer
from PyQt6.QtGui import QColor, QKeySequence, QPainter, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from translator_assistant.config import config


class Mode(Enum):
    TRANSLATION = auto()
    ASSISTANT = auto()


_RESIZE_MARGIN = 8

_CONTAINER_STYLE = """
QWidget#container {
    background-color: rgba(8, 12, 20, 218);
    border: 1px solid rgba(60, 180, 120, 70);
    border-radius: 10px;
}
"""

_CONTAINER_EDIT_STYLE = """
QWidget#container {
    background-color: rgba(8, 12, 20, 218);
    border: 2px dashed rgba(240, 192, 80, 200);
    border-radius: 10px;
}
"""

_SCROLL_STYLE = """
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical {
    background: rgba(255,255,255,12);
    width: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: rgba(60,180,120,140);
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover { background: rgba(80,210,150,200); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
"""


class BaseOverlay(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._mode = Mode.TRANSLATION
        self._edit_mode = False
        self._drag_active = False
        self._drag_offset: QPoint | None = None
        self._resize_active = False
        self._resize_edge: str | None = None
        self._resize_start_pos: QPoint | None = None
        self._resize_start_geom: QRect | None = None
        self._user_positioned = False
        self._user_sized = False
        self._audio_entries: list[tuple[str, str, str]] = []  # (language, original, translation)
        self._setup_window_flags()
        self._setup_geometry()
        self._setup_ui()
        self._setup_shortcuts()

    def _setup_window_flags(self) -> None:
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

    def _setup_geometry(self) -> None:
        screen = QApplication.primaryScreen()
        sg = screen.availableGeometry()
        h = 320
        w = min(config.overlay.width, sg.width() - 40)
        x = (sg.width() - w) // 2
        y = sg.height() - h - 20 if config.overlay.position == "bottom" else 20
        self.setGeometry(x, y, w, h)
        self.setMinimumSize(300, 100)

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self._container = QWidget()
        self._container.setObjectName("container")
        self._container.setStyleSheet(_CONTAINER_STYLE)
        self._container.setMouseTracking(True)
        self._container.installEventFilter(self)

        inner = QVBoxLayout(self._container)
        inner.setContentsMargins(14, 8, 14, 10)
        inner.setSpacing(4)

        # Status bar
        status_row = QHBoxLayout()
        self._dot = QLabel("●")
        self._dot.setStyleSheet("color: #e8a44e; font-size: 9px;")
        self._status_lbl = QLabel("inicializando...")
        self._status_lbl.setStyleSheet("color: #3a5a4a; font-size: 9px;")
        self._mode_lbl = QLabel("[TRADUÇÃO]")
        self._mode_lbl.setStyleSheet("color: #2a4a3a; font-size: 9px;")
        self._edit_lbl = QLabel("✥ MOVER/REDIM  —  Ctrl+Shift+E p/ sair")
        self._edit_lbl.setStyleSheet("color: #f0c050; font-size: 9px; font-weight: bold;")
        self._edit_lbl.hide()
        status_row.addWidget(self._dot)
        status_row.addWidget(self._status_lbl)
        status_row.addStretch()
        status_row.addWidget(self._edit_lbl)
        status_row.addWidget(self._mode_lbl)
        inner.addLayout(status_row)

        # Áudio traduzido — histórico completo navegável via scroll
        self._audio_scroll = QScrollArea()
        self._audio_scroll.setWidgetResizable(True)
        self._audio_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._audio_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._audio_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self._audio_scroll.setStyleSheet(_SCROLL_STYLE)

        self._audio_lbl = QLabel("🎤  aguardando áudio...")
        self._audio_lbl.setTextFormat(Qt.TextFormat.RichText)
        self._audio_lbl.setStyleSheet("color: #5bc4e8; font-size: 13px;")
        self._audio_lbl.setWordWrap(True)
        self._audio_lbl.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        self._audio_lbl.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._audio_scroll.setWidget(self._audio_lbl)
        inner.addWidget(self._audio_scroll, stretch=1)

        # Separador
        self._sep = QLabel("─" * 60)
        self._sep.setStyleSheet("color: rgba(60,180,120,40); font-size: 8px;")
        self._sep.hide()
        inner.addWidget(self._sep)

        # Tela traduzida
        self._screen_lbl = QLabel("")
        self._screen_lbl.setStyleSheet("color: #c85be8; font-size: 12px;")
        self._screen_lbl.setWordWrap(True)
        self._screen_lbl.hide()
        inner.addWidget(self._screen_lbl)

        # Pergunta detectada
        self._question_lbl = QLabel("")
        self._question_lbl.setStyleSheet("color: #e8c84e; font-size: 11px;")
        self._question_lbl.setWordWrap(True)
        self._question_lbl.hide()
        inner.addWidget(self._question_lbl)

        # Sugestões do assistente
        self._suggestion_lbl = QLabel("")
        self._suggestion_lbl.setStyleSheet("color: #8ac84e; font-size: 12px; font-style: italic;")
        self._suggestion_lbl.setWordWrap(True)
        self._suggestion_lbl.hide()
        inner.addWidget(self._suggestion_lbl)

        root.addWidget(self._container)
        self.adjustSize()

    def _setup_shortcuts(self) -> None:
        import keyboard
        QShortcut(QKeySequence("Ctrl+Shift+Q"), self).activated.connect(QApplication.quit)
        QShortcut(QKeySequence("Ctrl+Shift+T"), self).activated.connect(self._toggle_visibility)
        QShortcut(QKeySequence("Ctrl+Shift+M"), self).activated.connect(self._toggle_mode)
        # keyboard lib: hotkey global (funciona mesmo com WS_EX_TRANSPARENT)
        keyboard.add_hotkey(
            config.overlay.hotkey_edit,
            lambda: QTimer.singleShot(0, self._toggle_edit_mode),
        )

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 0))

    # ── Drag / resize ────────────────────────────────────────────────────────

    def eventFilter(self, obj, event) -> bool:  # type: ignore[override]
        if obj is self._container and self._edit_mode:
            t = event.type()
            if t == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                gpos = event.globalPosition().toPoint()
                lpos = self.mapFromGlobal(gpos)
                edge = self._get_resize_edge(lpos)
                if edge:
                    self._resize_active = True
                    self._resize_edge = edge
                    self._resize_start_pos = gpos
                    self._resize_start_geom = self.geometry()
                else:
                    self._drag_active = True
                    self._drag_offset = gpos - self.pos()
                return True
            elif t == QEvent.Type.MouseMove:
                gpos = event.globalPosition().toPoint()
                lpos = self.mapFromGlobal(gpos)
                if self._drag_active and self._drag_offset is not None:
                    self.move(gpos - self._drag_offset)
                    self._user_positioned = True
                elif self._resize_active:
                    self._apply_resize(gpos - self._resize_start_pos)
                else:
                    self._container.setCursor(
                        self._cursor_for_edge(self._get_resize_edge(lpos))
                    )
                return True
            elif t == QEvent.Type.MouseButtonRelease:
                self._drag_active = False
                self._resize_active = False
                self._drag_offset = None
                self._container.setCursor(Qt.CursorShape.ArrowCursor)
                return True
        return super().eventFilter(obj, event)

    def _get_resize_edge(self, lpos: QPoint) -> str | None:
        r = self.rect()
        x, y = lpos.x(), lpos.y()
        m = _RESIZE_MARGIN
        left   = x < m
        right  = x > r.width() - m
        top    = y < m
        bottom = y > r.height() - m
        if top and left:     return "nw"
        if top and right:    return "ne"
        if bottom and left:  return "sw"
        if bottom and right: return "se"
        if top:    return "n"
        if bottom: return "s"
        if left:   return "w"
        if right:  return "e"
        return None

    def _cursor_for_edge(self, edge: str | None) -> Qt.CursorShape:
        return {
            "nw": Qt.CursorShape.SizeFDiagCursor,
            "se": Qt.CursorShape.SizeFDiagCursor,
            "ne": Qt.CursorShape.SizeBDiagCursor,
            "sw": Qt.CursorShape.SizeBDiagCursor,
            "n":  Qt.CursorShape.SizeVerCursor,
            "s":  Qt.CursorShape.SizeVerCursor,
            "w":  Qt.CursorShape.SizeHorCursor,
            "e":  Qt.CursorShape.SizeHorCursor,
        }.get(edge, Qt.CursorShape.SizeAllCursor)

    def _apply_resize(self, delta: QPoint) -> None:
        g = QRect(self._resize_start_geom)
        dx, dy = delta.x(), delta.y()
        edge = self._resize_edge
        if "e" in edge: g.setRight(g.right() + dx)
        if "s" in edge: g.setBottom(g.bottom() + dy)
        if "w" in edge: g.setLeft(g.left() + dx)
        if "n" in edge: g.setTop(g.top() + dy)
        if g.width() >= 300 and g.height() >= 60:
            self.setGeometry(g)
            self._user_sized = True
            self._user_positioned = True

    def _toggle_edit_mode(self) -> None:
        self._edit_mode = not self._edit_mode
        if self._edit_mode:
            self._container.setStyleSheet(_CONTAINER_EDIT_STYLE)
            self._edit_lbl.show()
            logger.info("Modo edição ativo — arraste para mover, bordas para redimensionar")
        else:
            self._container.setStyleSheet(_CONTAINER_STYLE)
            self._edit_lbl.hide()
            self._container.setCursor(Qt.CursorShape.ArrowCursor)
            logger.info("Modo edição desativado")
        self._on_edit_mode_changed(self._edit_mode)

    def _on_edit_mode_changed(self, enabled: bool) -> None:
        """Hook para subclasses — ex: toggle WS_EX_TRANSPARENT no Windows."""

    # ── API pública ──────────────────────────────────────────────────────────

    def set_status(self, ok: bool, message: str) -> None:
        self._dot.setStyleSheet("color: #3dc87a; font-size: 9px;" if ok else "color: #e8a44e; font-size: 9px;")
        self._status_lbl.setText(message)

    def update_audio(self, original: str, translation: str = "", language: str = "") -> None:
        original = original.strip()
        if not original:
            return
        self._audio_entries.append((language.strip(), original, translation.strip()))
        self._rebuild_audio_html()
        self._reflow()

    def clear_audio(self) -> None:
        self._audio_entries.clear()
        self._audio_lbl.setText("🎤  aguardando áudio...")

    @staticmethod
    def _lang_badge(language: str) -> str:
        code = (language or "??").upper()
        return (
            f'<span style="background-color:#1e6a4a; color:#bdf0d2; '
            f'font-size:10px; font-weight:bold;">&nbsp;{html.escape(code)}&nbsp;</span>'
        )

    def _rebuild_audio_html(self) -> None:
        # Lembra se o usuário estava no fim antes de adicionar (para auto-scroll)
        sb = self._audio_scroll.verticalScrollBar()
        at_bottom = sb.value() >= sb.maximum() - 4

        parts: list[str] = []
        for language, original, translation in self._audio_entries:
            # Linha: [BADGE]  frase transcrita (idioma original)
            parts.append(
                f'<div>{self._lang_badge(language)}'
                f'<span style="color:#5bc4e8; font-size:13px;">'
                f'&nbsp;&nbsp;{html.escape(original)}</span></div>'
            )
            # Abaixo: tradução para o idioma alvo
            if translation and translation != original:
                parts.append(
                    f'<div style="color:#8ac84e; font-size:12px; margin-left:18px;">'
                    f'↳&nbsp;{html.escape(translation)}</div>'
                )
            parts.append('<div style="font-size:5px;">&nbsp;</div>')  # espaçamento
        self._audio_lbl.setText("".join(parts))

        if at_bottom:
            QTimer.singleShot(0, lambda: sb.setValue(sb.maximum()))

    def update_screen(self, translated: str, original: str = "") -> None:
        if not translated:
            self._screen_lbl.hide()
            self._sep.hide()
        else:
            self._screen_lbl.setText(f"🖥️  {translated}")
            self._screen_lbl.show()
            self._sep.show()
        self._reflow()

    def update_suggestion(self, question: str, suggestions: list[str]) -> None:
        if not suggestions:
            self._question_lbl.hide()
            self._suggestion_lbl.hide()
        else:
            self._question_lbl.setText(f"❓  {question}")
            self._question_lbl.show()
            text = "\n".join(
                f"{'💡' if i == 0 else '·'} {s}"
                for i, s in enumerate(suggestions[:config.llm.suggestion_count])
            )
            self._suggestion_lbl.setText(text)
            self._suggestion_lbl.show()
        self._reflow()

    def clear_suggestion(self) -> None:
        self._question_lbl.hide()
        self._suggestion_lbl.hide()
        self._reflow()

    def apply_invisibility(self) -> bool:
        raise NotImplementedError("Subclass must implement apply_invisibility()")

    # ── Internos ─────────────────────────────────────────────────────────────

    def _reflow(self) -> None:
        # Janela tem altura fixa (redimensionável pelo usuário); o scroll do
        # áudio absorve o overflow — não usamos mais adjustSize() para não
        # crescer infinitamente com o histórico acumulado.
        if not self._user_positioned:
            sg = QApplication.primaryScreen().availableGeometry()
            x = (sg.width() - self.width()) // 2
            y = sg.height() - self.height() - 20 if config.overlay.position == "bottom" else 20
            self.move(x, y)

    def _toggle_visibility(self) -> None:
        self.hide() if self.isVisible() else self.show()

    def _toggle_mode(self) -> None:
        if self._mode == Mode.TRANSLATION:
            self._mode = Mode.ASSISTANT
            self._mode_lbl.setText("[ASSISTENTE]")
            logger.info("Modo: Assistente de Reunião")
        else:
            self._mode = Mode.TRANSLATION
            self._mode_lbl.setText("[TRADUÇÃO]")
            self.clear_suggestion()
            logger.info("Modo: Tradução")
