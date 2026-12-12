"""텔레그램 봇: 업로드 전 미리보기 전송 + ✅/❌ 버튼으로 승인 받기.

웹훅 서버 없이 getUpdates 롱폴링으로 버튼 응답을 기다린다 (GitHub Actions 잡 안에서 대기).
"""

from __future__ import annotations

import json
import os
import time
from contextlib import ExitStack
from pathlib import Path

import requests

API = "https://api.telegram.org/bot{token}/{method}"
TEXT_LIMIT = 4096


class TelegramError(RuntimeError):
    pass


def _json(r: requests.Response) -> dict:
    try:
        body = r.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


class Telegram:
    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = str(chat_id)
        self.offset: int | None = None

    @classmethod
    def from_env(cls) -> "Telegram | None":
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        return cls(token, chat_id) if token and chat_id else None

    # 예외 메시지에 봇 토큰이 들어간 URL이 찍히지 않도록 직접 처리
    def _call(self, method: str, files=None, http_timeout: int = 60, **params):
        """params 는 그대로 텔레그램에 전달 (getUpdates 의 timeout=롱폴링 초 포함)."""
        url = API.format(token=self.token, method=method)
        try:
            r = requests.post(url, data=params, files=files, timeout=http_timeout)
        except requests.RequestException as e:
            raise TelegramError(f"{method} 네트워크 오류: {type(e).__name__}") from None
        body = _json(r)
        if not body.get("ok"):
            raise TelegramError(f"{method} 실패 ({r.status_code}): {body.get('description', '')}")
        return body["result"]

    # ── 보내기 ──
    def send_text(self, text: str, buttons: list[tuple[str, str]] | None = None) -> dict:
        params = {"chat_id": self.chat_id, "text": text[:TEXT_LIMIT], "disable_web_page_preview": "true"}
        if buttons:
            keyboard = [[{"text": label, "callback_data": data} for label, data in buttons]]
            params["reply_markup"] = json.dumps({"inline_keyboard": keyboard})
        return self._call("sendMessage", **params)

    def send_album(self, images: list[Path]) -> None:
        """슬라이드를 앨범으로 (최대 10장)."""
        with ExitStack() as stack:
            files = {f"p{i}": stack.enter_context(open(p, "rb")) for i, p in enumerate(images[:10])}
            media = [{"type": "photo", "media": f"attach://{k}"} for k in files]
            self._call("sendMediaGroup", files=files, http_timeout=120,
                       chat_id=self.chat_id, media=json.dumps(media))

    # ── 승인 대기 ──
    def drain(self) -> None:
        """예전에 눌린 버튼이 오늘 승인으로 처리되지 않도록 쌓인 업데이트를 비움."""
        updates = self._call("getUpdates", offset=-1)
        self.offset = updates[-1]["update_id"] + 1 if updates else None

    def wait_for_decision(self, post_id: str, timeout_s: int) -> str | None:
        """'approve' / 'reject' / None(시간 초과)."""
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            poll = int(min(50, max(1, deadline - time.time())))
            params = {"timeout": poll, "allowed_updates": json.dumps(["callback_query"])}
            if self.offset is not None:
                params["offset"] = self.offset
            try:
                updates = self._call("getUpdates", http_timeout=poll + 15, **params)
            except TelegramError as e:
                print(f"  ! {e} — 5초 후 재시도")
                time.sleep(5)
                continue
            for u in updates:
                self.offset = u["update_id"] + 1
                decision = self._handle(u.get("callback_query"), post_id)
                if decision:
                    self._call("getUpdates", offset=self.offset)  # 처리한 업데이트 확정
                    return decision
        return None

    def _handle(self, cq: dict | None, post_id: str) -> str | None:
        if not cq:
            return None
        chat = str(cq.get("message", {}).get("chat", {}).get("id", ""))
        if chat != self.chat_id:  # 내 채팅방이 아닌 곳에서 온 버튼은 무시
            return None
        action, _, target = cq.get("data", "").partition(":")
        if target != post_id or action not in ("approve", "reject"):
            self._call("answerCallbackQuery", callback_query_id=cq["id"], text="지난 게시물 버튼이에요")
            return None
        reply = "업로드할게요!" if action == "approve" else "이번 건 버릴게요"
        self._call("answerCallbackQuery", callback_query_id=cq["id"], text=reply)
        msg = cq["message"]
        self._call("editMessageReplyMarkup", chat_id=self.chat_id, message_id=msg["message_id"],
                   reply_markup=json.dumps({"inline_keyboard": []}))
        return action


def find_chat_ids(token: str) -> list[dict]:
    """봇에게 아무 메시지나 보낸 뒤 실행하면 chat id 를 알려줌 (초기 설정용)."""
    t = Telegram(token, "")
    chats = {}
    for u in t._call("getUpdates"):
        msg = u.get("message") or u.get("edited_message") or {}
        chat = msg.get("chat")
        if chat:
            chats[chat["id"]] = {"chat_id": chat["id"], "name": chat.get("username") or chat.get("title") or chat.get("first_name")}
    return list(chats.values())
