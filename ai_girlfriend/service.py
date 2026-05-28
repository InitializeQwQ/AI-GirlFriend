from __future__ import annotations

import json
import logging
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .client import OpenAIChatClient
from .config import AppConfig

NEGATIVE_WORDS = ("滚", "烦", "别理我", "讨厌", "生气", "难受", "emo", "伤心")
POSITIVE_WORDS = ("爱你", "抱抱", "乖", "喜欢你", "想你", "亲亲", "开心")
FALLBACK_REPLIES = [
    "唔...网好像有点卡，等等我呀~",
    "哎呀我刚刚愣了一下，再和我说一次嘛~",
    "信号好像不太乖，我缓一下就回来陪你。",
]


@dataclass(slots=True)
class SessionState:
    history: list[dict[str, str]] = field(default_factory=list)
    mood: float = 0.6


class AIGirlfriendService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.client = OpenAIChatClient(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            params=config.model_params,
        )
        self._sessions: dict[str, SessionState] = self._load_history()
        self._memory = self._load_memory()
        self._logger = self._build_logger()

    def _build_logger(self) -> logging.Logger:
        logger = logging.getLogger("ai_girlfriend")
        if logger.handlers:
            return logger

        logger.setLevel(logging.INFO)
        handler = logging.FileHandler(self.config.runtime.log_file, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
        logger.addHandler(handler)
        return logger

    def _load_memory(self) -> dict[str, dict[str, str]]:
        if not self.config.runtime.enable_long_term_memory:
            return {}

        path = self.config.runtime.memory_file
        if not path.exists():
            return {}

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

        memory: dict[str, dict[str, str]] = {}
        for session_id, items in raw.items():
            if isinstance(items, dict):
                memory[session_id] = {str(k): str(v) for k, v in items.items()}
        return memory

    def _save_memory(self) -> None:
        if not self.config.runtime.enable_long_term_memory:
            return

        path = self.config.runtime.memory_file
        path.write_text(
            json.dumps(self._memory, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _history_storage_path(self) -> Path:
        base_path = self.config.runtime.history_file
        suffix = base_path.suffix
        stem = base_path.stem
        mode = self.config.app_mode.strip().lower() or "default"
        return base_path.with_name(f"{stem}_{mode}{suffix}")

    def _load_history(self) -> dict[str, SessionState]:
        path = self._history_storage_path()
        if not path.exists():
            return defaultdict(SessionState)

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return defaultdict(SessionState)

        previous_mode = ""
        previous_style_preset = ""
        meta = raw.get("__meta__")
        if isinstance(meta, dict):
            previous_mode = str(meta.get("app_mode", "")).strip().lower()
            previous_style_preset = str(meta.get("style_preset", "")).strip()

        current_mode = self.config.app_mode.strip().lower()
        current_style_preset = self.config.persona.preset_name.strip()
        if (
            (previous_mode and previous_mode != current_mode)
            or (previous_style_preset and previous_style_preset != current_style_preset)
        ):
            path.write_text(
                json.dumps(
                    {
                        "__meta__": {
                            "app_mode": current_mode,
                            "style_preset": current_style_preset,
                        }
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            return defaultdict(SessionState)

        sessions: defaultdict[str, SessionState] = defaultdict(SessionState)
        for session_id, payload in raw.items():
            if session_id == "__meta__":
                continue
            if not isinstance(payload, dict):
                continue

            history = payload.get("history", [])
            mood = payload.get("mood", 0.6)
            if not isinstance(history, list):
                history = []
            if not isinstance(mood, (int, float)):
                mood = 0.6

            cleaned_history: list[dict[str, str]] = []
            for item in history:
                if not isinstance(item, dict):
                    continue
                role = str(item.get("role", "")).strip()
                content = str(item.get("content", "")).strip()
                if role and content:
                    cleaned_history.append({"role": role, "content": content})

            sessions[str(session_id)] = SessionState(
                history=cleaned_history,
                mood=max(0.0, min(1.0, float(mood))),
            )

        return sessions

    def _save_history(self) -> None:
        path = self._history_storage_path()
        payload: dict[str, object] = {
            "__meta__": {
                "app_mode": self.config.app_mode.strip().lower(),
                "style_preset": self.config.persona.preset_name.strip(),
            }
        }
        payload.update({
            session_id: {"history": state.history, "mood": state.mood}
            for session_id, state in self._sessions.items()
            if state.history
        })
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def reset_history(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
        self._save_history()

    def reset_all(self) -> None:
        self._sessions.clear()
        self._memory.clear()
        self._save_history()
        self._save_memory()

    def _estimate_tokens(self, text: str) -> int:
        return len(text) // 2 + len(text) // 10 + 4

    def _trim_history(self, state: SessionState) -> None:
        while len(state.history) > self.config.max_history:
            state.history.pop(0)

        max_history_tokens = self.config.runtime.max_history_tokens
        while state.history:
            total_tokens = sum(self._estimate_tokens(item["content"]) for item in state.history)
            if total_tokens <= max_history_tokens:
                break
            state.history.pop(0)

    def _update_mood(self, state: SessionState, user_input: str) -> None:
        if any(word in user_input for word in NEGATIVE_WORDS):
            state.mood -= 0.3
        elif any(word in user_input for word in POSITIVE_WORDS):
            state.mood += 0.2
        else:
            if state.mood > 0.6:
                state.mood = max(0.6, state.mood - 0.05)
            elif state.mood < 0.6:
                state.mood = min(0.6, state.mood + 0.05)

        state.mood = max(0.0, min(1.0, state.mood))

    def _build_mood_hint(self, mood: float) -> str:
        if mood < 0.3:
            return "当前情绪：你现在心情不太好，说话会带一点委屈和小脾气，但别太过火。"
        if mood > 0.8:
            return "当前情绪：你现在特别开心，语气会更甜一点、更主动一点。"
        return "当前情绪：你现在状态平稳自然，像平时聊天那样温柔接话。"

    def _build_time_context(self) -> str:
        if not self.config.runtime.enable_time_awareness:
            return ""

        hour = datetime.now().hour
        if 6 <= hour < 10:
            return f"当前时间：早上{hour}点，可以自然地说早安、起床、元气一点。"
        if 10 <= hour < 14:
            return f"当前时间：中午{hour}点，可以顺带关心吃饭和午休。"
        if 14 <= hour < 18:
            return f"当前时间：下午{hour}点，语气保持轻松陪伴。"
        if 18 <= hour < 22:
            return f"当前时间：晚上{hour}点，适合休息、吃饭、放松的话题。"
        return f"当前时间：深夜{hour}点，语气要更轻、更温柔，也可以提醒别太晚睡。"

    def _remember_from_text(self, session_id: str, user_input: str) -> None:
        if not self.config.runtime.enable_long_term_memory:
            return

        memory = self._memory.setdefault(session_id, {})
        text = user_input.strip()

        patterns = (
            ("我叫", "名字"),
            ("我喜欢", "喜欢"),
            ("我最喜欢", "最喜欢"),
            ("我讨厌", "讨厌"),
            ("我不喜欢", "不喜欢"),
            ("我爱吃", "爱吃"),
            ("我不吃", "不吃"),
        )
        changed = False

        for prefix, key in patterns:
            if text.startswith(prefix):
                value = text.removeprefix(prefix).strip(" ：:，,。.!！?")
                if value:
                    memory[key] = value
                    changed = True
                break

        if changed:
            self._save_memory()

    def _build_memory_context(self, session_id: str) -> str:
        if not self.config.runtime.enable_long_term_memory:
            return ""

        memory = self._memory.get(session_id, {})
        if not memory:
            return ""

        memory_str = "；".join(f"{key}={value}" for key, value in memory.items())
        return f"你记住的用户信息：{memory_str}。聊天时可以自然提到，但不要生硬背诵。"

    def _build_messages(self, session_id: str, user_input: str) -> list[dict[str, str]]:
        state = self._sessions[session_id]
        self._update_mood(state, user_input)
        self._remember_from_text(session_id, user_input)

        state.history.append({"role": "user", "content": user_input})
        self._trim_history(state)
        self._save_history()

        system_prompt = self.config.persona.build_system_prompt(
            mood_hint=self._build_mood_hint(state.mood),
            time_context=self._build_time_context(),
            memory_context=self._build_memory_context(session_id),
        )

        return [{"role": "system", "content": system_prompt}, *state.history]

    def _append_emoji(self, reply: str) -> str:
        if not self.config.runtime.enable_emoji:
            return reply

        emotion_map = {
            "生气": ["😤", "😒"],
            "撒娇": ["🥰", "🙈"],
            "委屈": ["😢", "🥺"],
            "开心": ["😊", "😉"],
        }
        if any(word in reply for word in ("哼", "讨厌", "生气")):
            return reply + random.choice(emotion_map["生气"])
        if any(word in reply for word in ("抱抱", "喜欢", "爱你")):
            return reply + random.choice(emotion_map["撒娇"])
        if any(word in reply for word in ("委屈", "难过")):
            return reply + random.choice(emotion_map["委屈"])
        return reply

    def _store_reply(self, session_id: str, reply: str) -> None:
        state = self._sessions[session_id]
        state.history.append({"role": "assistant", "content": reply})
        self._trim_history(state)
        self._save_history()

    def _log_chat(self, session_id: str, user_input: str, reply: str) -> None:
        mood = self._sessions[session_id].mood
        self._logger.info("session=%s mood=%.2f user=%s", session_id, mood, user_input)
        self._logger.info("session=%s reply=%s", session_id, reply)

    def chat(self, session_id: str, user_input: str) -> str:
        messages = self._build_messages(session_id, user_input)

        for attempt in range(self.config.runtime.retry_count):
            try:
                reply = self.client.chat(messages)
                reply = self._append_emoji(reply)
                self._store_reply(session_id, reply)
                self._log_chat(session_id, user_input, reply)
                return reply
            except Exception as exc:
                if attempt == self.config.runtime.retry_count - 1:
                    fallback = random.choice(FALLBACK_REPLIES)
                    self._logger.error("session=%s error=%s", session_id, exc)
                    return fallback
                time.sleep(self.config.runtime.retry_backoff_seconds * (2**attempt))

        return random.choice(FALLBACK_REPLIES)
