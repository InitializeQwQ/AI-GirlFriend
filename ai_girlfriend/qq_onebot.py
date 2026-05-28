from __future__ import annotations

import asyncio
import json
import uuid
from http import HTTPStatus
from typing import Any
from urllib.parse import parse_qs, urlparse

from websockets.exceptions import ConnectionClosed
from websockets.legacy.server import WebSocketServerProtocol, serve

from .config import AppConfig
from .service import AIGirlfriendService


class OneBotQQBridge:
    def __init__(self, config: AppConfig, service: AIGirlfriendService) -> None:
        self.config = config
        self.service = service
        self._ws: WebSocketServerProtocol | None = None
        self._send_lock: asyncio.Lock | None = None

    def _should_handle(self, event: dict[str, Any]) -> bool:
        if event.get("post_type") != "message":
            return False
        if event.get("message_type") != "private":
            return False
        if event.get("sub_type") not in {None, "friend"}:
            return False
        if not self.config.qq.reply_self and event.get("user_id") == event.get("self_id"):
            return False
        if event.get("raw_message", "").strip() == "":
            return False

        if self.config.qq.allow_all_users:
            return True

        allowed_users = self.config.qq.allowed_users
        if not allowed_users:
            return False
        if str(event.get("user_id")) not in allowed_users:
            return False
        return True

    def _extract_token(self, path: str, headers: Any) -> str | None:
        auth_header = headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.removeprefix("Bearer ").strip()

        query = parse_qs(urlparse(path).query)
        for key in ("access_token", "token"):
            values = query.get(key)
            if values:
                return values[0].strip()
        return None

    def _process_request(self, path: str, headers: Any) -> Any:
        request_path = urlparse(path).path or "/"
        if request_path != self.config.qq.ws_path:
            body = b"Not Found"
            return HTTPStatus.NOT_FOUND, [("Content-Length", str(len(body)))], body

        expected_token = self.config.qq.access_token
        if not expected_token:
            return None

        received_token = self._extract_token(path, headers)
        if received_token == expected_token:
            return None

        body = b"Forbidden"
        return HTTPStatus.FORBIDDEN, [("Content-Length", str(len(body)))], body

    async def _send_private_msg(self, user_id: str, message: str) -> None:
        if self._ws is None or self._send_lock is None:
            return

        payload = {
            "action": "send_private_msg",
            "params": {"user_id": int(user_id), "message": message},
            "echo": f"reply-{uuid.uuid4()}",
        }
        async with self._send_lock:
            await self._ws.send(json.dumps(payload, ensure_ascii=False))

    async def _handle_message(self, event: dict[str, Any]) -> None:
        user_id = str(event["user_id"])
        session_id = f"qq:{user_id}"
        text = str(event.get("raw_message") or event.get("message") or "").strip()

        if text.lower() == "/reset":
            self.service.reset_history(session_id)
            await self._send_private_msg(
                user_id=user_id,
                message="好呀，这段聊天我先忘掉啦，我们重新开始~",
            )
            return
        if text.lower() == "/reset_all":
            self.service.reset_all()
            await self._send_private_msg(
                user_id=user_id,
                message="好哦，我把聊天记录和记忆都清空啦，我们像第一次认识一样重新开始吧~",
            )
            return

        reply = await asyncio.to_thread(self.service.chat, session_id, text)
        await self._send_private_msg(user_id=user_id, message=reply)

    async def _on_connection(self, ws: WebSocketServerProtocol, path: str) -> None:
        self._ws = ws
        print(f"[QQ] NapCat 已连接: {path}")

        try:
            async for raw_message in ws:
                try:
                    event = json.loads(raw_message)
                except json.JSONDecodeError:
                    print("[QQ] 收到非 JSON 消息，已忽略")
                    continue

                if self._should_handle(event):
                    print(f"[QQ] 收到私聊: {event.get('user_id')}")
                    asyncio.create_task(self._handle_message(event))
        except ConnectionClosed as exc:
            print(f"[QQ] 连接关闭: code={exc.code}, reason={exc.reason}")
        except Exception as exc:
            print(f"[QQ] 连接异常: {exc}")
        finally:
            if self._ws is ws:
                self._ws = None

    async def _serve_forever(self) -> None:
        self._send_lock = asyncio.Lock()
        async with serve(
            self._on_connection,
            self.config.qq.ws_host,
            self.config.qq.ws_port,
            process_request=self._process_request,
            ping_interval=20,
            ping_timeout=20,
        ):
            await asyncio.Future()

    def run_forever(self) -> None:
        print("[QQ] 正在启动 OneBot 反向 WebSocket 服务...")
        print("[QQ] 提醒：个人 QQ 号接入依赖非官方兼容层，请自行评估风控风险。")
        print(
            f"[QQ] 等待 NapCat 连接: ws://{self.config.qq.ws_host}:"
            f"{self.config.qq.ws_port}{self.config.qq.ws_path}"
        )
        asyncio.run(self._serve_forever())
