from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path

from .models import RawMessage, Session, Turn

# Formatos comuns de exportacao do WhatsApp (Android PT/EN e iOS PT/EN)
_ANDROID_RE = re.compile(
    r"^(\d{1,2}/\d{1,2}/\d{2,4})[,\s]+(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\s*[-–]\s*([^:]+?):\s(.*)$"
)
_IOS_RE = re.compile(
    r"^\[(\d{1,2}/\d{1,2}/\d{2,4})[,\s]+(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\]\s([^:]+?):\s(.*)$"
)

# Sanitizacao deterministica de PII
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,3}\)?[\s.-]?)?\d{4,5}[\s.-]?\d{4}(?!\w)")

# Marcadores de midia/sistema
_MEDIA_MARKERS = (
    "<media omitted>",
    "<mídia oculta>",
    "arquivo de mídia oculto",
    "imagem ocultada",
    "áudio ocultado",
    "video omitted",
    "image omitted",
    "sticker omitted",
)

_SYSTEM_SNIPPETS = (
    "as mensagens e as ligações são protegidas",
    "messages and calls are end-to-end encrypted",
    "mensagem apagada",
    "this message was deleted",
)

_MONOSYLLABIC_TOKENS = {
    "ok", "blz", "beleza", "sim", "nao", "não", "s", "n", "ta", "tá",
    "uhum", "aham", "kkk", "kkkk", "haha", "legal", "show", "top",
    "entendi", "sei", "pode", "fechou", "tranquilo", "boa", "valeu",
    "vlw", "hm", "hmm", "k", "kk", "yep", "nope", "sure", "cool", "nice",
}

_DATE_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%y %H:%M:%S",
    "%d/%m/%y %H:%M",
    "%m/%d/%Y %I:%M:%S %p",
    "%m/%d/%Y %I:%M %p",
    "%m/%d/%y %I:%M %p",
    "%m/%d/%Y %H:%M",
)


def _parse_timestamp(date_str: str, time_str: str) -> datetime:
    cleaned = f"{date_str.strip()} {time_str.strip().upper()}"
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    raise ValueError(f"Formato de data/hora nao suportado: {cleaned}")


def sanitize_pii(text: str) -> str:
    """Mascara URLs, e-mails e telefones preservando o marcador semantico."""
    text = _URL_RE.sub("[URL]", text)
    text = _EMAIL_RE.sub("[EMAIL]", text)
    text = _PHONE_RE.sub("[PHONE]", text)
    return text.strip()


def _is_media_message(text: str) -> bool:
    low = text.strip().lower()
    return any(marker in low for marker in _MEDIA_MARKERS)


def _is_system_noise(text: str) -> bool:
    low = text.strip().lower()
    return any(snippet in low for snippet in _SYSTEM_SNIPPETS)


def _is_monosyllabic_turn(text: str) -> bool:
    cleaned = re.sub(r"[^\w\sáàâãéêíóôõúç]", "", text.lower()).strip()
    if not cleaned:
        return True
    words = cleaned.split()
    if len(words) == 1:
        return True
    if len(words) == 2 and all(w in _MONOSYLLABIC_TOKENS for w in words):
        return True
    return False


def parse_whatsapp_text(
    raw_text: str,
    sender_aliases: dict[str, str] | None = None,
    sanitize: bool = True,
) -> list[RawMessage]:
    """Faz parse de exportacao .txt do WhatsApp (Android/iOS) com suporte a multilinha."""
    aliases = sender_aliases or {}
    messages: list[RawMessage] = []
    msg_id = 0

    for raw_line in raw_text.splitlines():
        line = raw_line.lstrip("\ufeff\u200e").rstrip()
        if not line:
            continue

        match = _ANDROID_RE.match(line) or _IOS_RE.match(line)
        if match:
            date_str, time_str, sender_raw, body = match.groups()
            if _is_system_noise(body):
                continue
            ts = _parse_timestamp(date_str, time_str)
            sender = aliases.get(sender_raw.strip(), sender_raw.strip())
            is_media = _is_media_message(body)
            clean_body = "[MEDIA]" if is_media else (sanitize_pii(body) if sanitize else body.strip())
            msg_id += 1
            messages.append(
                RawMessage(
                    msg_id=msg_id,
                    timestamp=ts,
                    sender=sender,
                    text=clean_body,
                    is_media=is_media,
                )
            )
        elif messages:
            extra = sanitize_pii(line) if sanitize else line.strip()
            messages[-1].text = f"{messages[-1].text}\n{extra}".strip()

    return messages


def parse_whatsapp_file(
    path: str | Path,
    sender_aliases: dict[str, str] | None = None,
    sanitize: bool = True,
) -> list[RawMessage]:
    content = Path(path).read_text(encoding="utf-8")
    return parse_whatsapp_text(content, sender_aliases=sender_aliases, sanitize=sanitize)


def build_sessions_and_turns(
    messages: list[RawMessage],
    burst_window_minutes: float = 2.0,
    session_gap_hours: float = 4.0,
) -> list[Session]:
    """Agrupa rajadas consecutivas em Turnos e segmenta pausas longas em Sessoes."""
    if not messages:
        return []

    ordered = sorted(messages, key=lambda m: (m.timestamp, m.msg_id))
    burst_delta = timedelta(minutes=burst_window_minutes)
    session_delta = timedelta(hours=session_gap_hours)

    sessions: list[Session] = []
    session_id = 1
    turn_id = 0

    current_turns: list[Turn] = []
    current_session_start = ordered[0].timestamp
    gap_before_hours: float | None = None

    buf_sender = ordered[0].sender
    buf_start = ordered[0].timestamp
    buf_end = ordered[0].timestamp
    buf_ids = [ordered[0].msg_id]
    buf_texts = [ordered[0].text]

    def flush_turn(target_session_id: int) -> None:
        nonlocal turn_id
        turn_id += 1
        combined = " | ".join(buf_texts)
        words = [w for w in re.findall(r"\b[\wáàâãéêíóôõúç]+\b", combined) if w != "MEDIA"]
        current_turns.append(
            Turn(
                turn_id=turn_id,
                session_id=target_session_id,
                sender=buf_sender,
                start_ts=buf_start,
                end_ts=buf_end,
                msg_ids=list(buf_ids),
                text=combined,
                word_count=len(words),
                question_count=combined.count("?"),
                is_monosyllabic=_is_monosyllabic_turn(combined),
            )
        )

    for msg in ordered[1:]:
        gap = msg.timestamp - buf_end
        if gap >= session_delta:
            flush_turn(session_id)
            sessions.append(
                Session(
                    session_id=session_id,
                    start_ts=current_session_start,
                    end_ts=current_turns[-1].end_ts,
                    gap_before_hours=gap_before_hours,
                    initiator=current_turns[0].sender,
                    turns=current_turns,
                )
            )
            session_id += 1
            current_turns = []
            current_session_start = msg.timestamp
            gap_before_hours = round(gap.total_seconds() / 3600.0, 2)
            buf_sender = msg.sender
            buf_start = msg.timestamp
            buf_end = msg.timestamp
            buf_ids = [msg.msg_id]
            buf_texts = [msg.text]
        elif msg.sender == buf_sender and gap <= burst_delta:
            buf_end = msg.timestamp
            buf_ids.append(msg.msg_id)
            buf_texts.append(msg.text)
        else:
            flush_turn(session_id)
            buf_sender = msg.sender
            buf_start = msg.timestamp
            buf_end = msg.timestamp
            buf_ids = [msg.msg_id]
            buf_texts = [msg.text]

    flush_turn(session_id)
    sessions.append(
        Session(
            session_id=session_id,
            start_ts=current_session_start,
            end_ts=current_turns[-1].end_ts,
            gap_before_hours=gap_before_hours,
            initiator=current_turns[0].sender,
            turns=current_turns,
        )
    )
    return sessions
