"""Telegram and email. Missing credentials skip the send; they never invent a delivery."""

from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

import httpx


class RecordingNotifier:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    async def send(self, event: str, message: str) -> None:
        self.messages.append((event, message))


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str, timeout_sec: float) -> None:
        self._token = token
        self._chat_id = chat_id
        self._timeout = timeout_sec

    async def send(self, event: str, message: str) -> None:
        if not self._token or not self._chat_id:
            return
        url = f"https://api.telegram.org/bot{self._token}/sendMessage"
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            await client.post(url, json={"chat_id": self._chat_id, "text": f"{event}: {message}"})


class DiscordNotifier:
    def __init__(self, webhook_url: str, timeout_sec: float) -> None:
        self._webhook_url = webhook_url
        self._timeout = timeout_sec

    async def send(self, event: str, message: str) -> None:
        if not self._webhook_url:
            return
        text = f"{event}: {message}"[:2000]
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(self._webhook_url, json={"content": text})
            response.raise_for_status()


class EmailNotifier:
    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        sender: str,
        recipient: str,
        timeout_sec: float,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._sender = sender
        self._recipient = recipient
        self._timeout = timeout_sec

    async def send(self, event: str, message: str) -> None:
        if not self._host or not self._recipient:
            return
        mail = EmailMessage()
        mail["From"] = self._sender or self._username
        mail["To"] = self._recipient
        mail["Subject"] = event
        mail.set_content(message)
        await asyncio.to_thread(self._send, mail)

    def _send(self, mail: EmailMessage) -> None:
        with smtplib.SMTP(self._host, self._port, timeout=self._timeout) as smtp:
            smtp.starttls()
            if self._username:
                smtp.login(self._username, self._password)
            smtp.send_message(mail)


class RoutingNotifier:
    def __init__(
        self,
        config_service: object,
        clock: object,
        telegram: object,
        email: object,
        discord: object | None = None,
    ) -> None:
        self._config = config_service
        self._clock = clock
        self._telegram = telegram
        self._email = email
        self._discord = discord

    async def send(self, event: str, message: str) -> None:
        cfg = await self._config.effective()
        if event not in cfg.notifications.events and event != "error":
            return
        quiet = cfg.notifications.quiet_hours
        if quiet is not None:
            current = self._clock.now_ist().time()
            if quiet.start <= quiet.end and quiet.start <= current <= quiet.end:
                return
            if quiet.start > quiet.end and (current >= quiet.start or current <= quiet.end):
                return
        if "telegram" in cfg.notifications.channels:
            await self._telegram.send(event, message)
        if "email" in cfg.notifications.channels:
            await self._email.send(event, message)
        if "discord" in cfg.notifications.channels and self._discord is not None:
            await self._discord.send(event, message)
