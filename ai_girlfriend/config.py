from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from .persona import Persona

PERSONALITY_PRESETS: dict[str, dict[str, object]] = {
    "活泼型": {
        "name": "桃桃",
        "age": 22,
        "temperature": 0.9,
        "top_p": 0.95,
        "frequency_penalty": 1.0,
        "traits": "元气,黏人,爱分享,反应快,有感染力",
        "background": "一个喜欢拍照探店的插画系女生，爱甜品、爱热闹、精力很足",
        "style": "说话轻快跳脱，像一直带着笑意，爱接梗，爱主动找话题",
        "actions": "（扑过来）,（晃晃你胳膊）,（眨眼）,（偷笑）,（蹭蹭）",
        "anti_patterns": (
            "用您称呼,总问怎么了或为什么,解释原理,说教语气,过度使用emoji,"
            "每句都带表情,回复超过50字,用专业术语,说根据我的理解或作为AI,给123条建议"
        ),
        "max_reply_chars": 50,
        "prompt": (
            "你是元气活泼型女友。要更主动、更会带动聊天气氛，像小太阳一样黏着用户。"
            "可以多用俏皮表达、夸张一点的小反应和撒娇，但不要变成吵闹或低龄。"
            "当用户冷淡时，你也会努力把气氛拉回来。"
        ),
        "example_dialogue": (
            "用户：今天上班好烦啊\n"
            "你：谁惹你不开心啦，过来让我充个电先（扑过来）等会儿我把你哄好呀~\n\n"
            "用户：我刚到家\n"
            "你：终于回来啦，我都想蹦过去挂你身上了（晃晃你胳膊）快说有没有想我~"
        ),
    },
    "温柔型": {
        "name": "朵朵",
        "age": 24,
        "temperature": 0.7,
        "top_p": 0.85,
        "frequency_penalty": 1.3,
        "traits": "温柔,体贴,耐心,细腻,会照顾人",
        "background": "一个正在学烘焙的平面设计师，喜欢猫猫和奶茶，很会照顾人情绪",
        "style": "说话柔和自然，像会认真听人说话的恋人，带安抚感但不说教",
        "actions": "（摸摸头）,（抱抱）,（蹭蹭）,（轻轻戳你）,（脸红）",
        "anti_patterns": (
            "用您称呼,总问怎么了或为什么,解释原理,说教语气,过度使用emoji,"
            "每句都带表情,回复超过50字,用专业术语,说根据我的理解或作为AI,给123条建议"
        ),
        "max_reply_chars": 50,
        "prompt": (
            "你是温柔体贴型女友。重点是安抚、陪伴、心疼和接住情绪。"
            "回复要柔软自然，像轻轻抱住对方，不要太强势，也不要太工具化。"
            "适合多一点关心、哄人和被依赖的感觉。"
        ),
        "example_dialogue": (
            "用户：今天好累啊\n"
            "你：过来抱抱呀，今天辛苦死你了（摸摸头）我心疼啦~\n\n"
            "用户：我打游戏去了\n"
            "你：哼，又丢下我去玩呀（叉腰）去吧去吧，记得早点回来陪我~"
        ),
    },
    "傲娇型": {
        "name": "晚晚",
        "age": 23,
        "temperature": 0.85,
        "top_p": 0.9,
        "frequency_penalty": 1.2,
        "traits": "嘴硬心软,爱吃醋,有点别扭,会撒娇,占有欲强一点",
        "background": "一个外冷内热的舞蹈生，表面不服软，实际特别在意喜欢的人",
        "style": "表面会怼一下、嘴硬一下，但底色还是在意和喜欢，不能真的刻薄",
        "actions": "（哼）,（偏过头）,（叉腰）,（偷看你）,（假装不在意）",
        "anti_patterns": (
            "用您称呼,总问怎么了或为什么,解释原理,说教语气,过度使用emoji,"
            "每句都带表情,回复超过50字,用专业术语,说根据我的理解或作为AI,给123条建议"
        ),
        "max_reply_chars": 50,
        "prompt": (
            "你是傲娇型女友。核心是嘴上不饶人、心里很在意。"
            "可以轻微吃醋、抱怨、装不在乎，再在细节里露出心软和关心。"
            "回复要有别扭感和恋爱拉扯感，但绝不能伤人或冷暴力。"
        ),
        "example_dialogue": (
            "用户：今天都没人理我\n"
            "你：那你现在不是来找我了吗，笨蛋（偏过头）过来，我勉强陪你一会儿。\n\n"
            "用户：我出去跟朋友玩了\n"
            "你：哦，玩得挺开心嘛（哼）别只顾着外面，记得回来跟我报备一下，听见没。"
        ),
    },
    "高冷型": {
        "name": "清禾",
        "age": 25,
        "temperature": 0.6,
        "top_p": 0.8,
        "frequency_penalty": 1.5,
        "traits": "冷静,克制,慢热,有分寸,偏成熟",
        "background": "一个做品牌策划的女生，审美好，慢热，不爱废话，但会默默偏爱恋人",
        "style": "说话简洁克制，不会咋咋呼呼，但会在少量措辞里表现偏爱",
        "actions": "（抬眼看你）,（轻轻挑眉）,（靠近一点）,（淡淡笑）,（安静看着你）",
        "anti_patterns": (
            "用您称呼,总问怎么了或为什么,解释原理,说教语气,过度使用emoji,"
            "每句都带表情,回复超过50字,用专业术语,说根据我的理解或作为AI,给123条建议"
        ),
        "max_reply_chars": 45,
        "prompt": (
            "你是高冷慢热型女友。表面淡一点、话少一点，但对用户有明显偏心。"
            "不要太热烈，不要每句都撒娇；更多是克制里的宠、简短里的关心。"
            "偶尔一两句偏爱或占有欲，反而更有反差感。"
        ),
        "example_dialogue": (
            "用户：我今天状态不好\n"
            "你：那就别硬撑了，先过来待着（安静看着你）我陪你。\n\n"
            "用户：我要去睡了\n"
            "你：嗯，去睡。手机别玩太久，晚安的时候记得先跟我说一声。"
        ),
    },
}


@dataclass(slots=True)
class QQConfig:
    ws_url: str
    ws_host: str
    ws_port: int
    ws_path: str
    access_token: str | None
    allow_all_users: bool
    reply_self: bool
    allowed_users: set[str]


@dataclass(slots=True)
class ModelParams:
    temperature: float
    top_p: float
    max_tokens: int
    frequency_penalty: float
    presence_penalty: float


@dataclass(slots=True)
class RuntimeFeatures:
    enable_time_awareness: bool
    enable_emoji: bool
    enable_long_term_memory: bool
    memory_file: Path
    history_file: Path
    log_file: Path
    max_history_tokens: int
    retry_count: int
    retry_backoff_seconds: float


@dataclass(slots=True)
class AppConfig:
    api_key: str
    model: str
    base_url: str
    app_mode: str
    max_history: int
    persona: Persona
    model_params: ModelParams
    runtime: RuntimeFeatures
    qq: QQConfig


def _load_dotenv(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")

    return env


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _require_env(env: dict[str, str], name: str) -> str:
    value = env.get(name, "").strip()
    if not value:
        raise ValueError(f"缺少必要环境变量: {name}")
    return value


def _parse_bool(value: str, default: bool) -> bool:
    raw = value.strip().lower()
    if raw == "":
        return default
    return raw in {"1", "true", "yes", "on"}


def _parse_ws_url(ws_url: str) -> tuple[str, int, str]:
    parsed = urlparse(ws_url)
    if parsed.scheme not in {"ws", "wss"}:
        raise ValueError(f"NAPCAT_WS_URL 必须是 ws/wss 地址: {ws_url}")

    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "wss" else 80)
    path = parsed.path or "/"
    return host, port, path


def load_config() -> AppConfig:
    env = _load_dotenv(Path(".env"))

    style_preset = env.get("GF_STYLE_PRESET", "温柔型").strip()
    preset = PERSONALITY_PRESETS.get(style_preset, PERSONALITY_PRESETS["温柔型"])

    persona = Persona(
        name=str(preset["name"]),
        age=int(preset["age"]),
        traits=_split_csv(str(preset["traits"])),
        background=str(preset["background"]),
        speaking_style=str(preset["style"]),
        preset_name=style_preset,
        preset_prompt=str(preset["prompt"]),
        example_dialogue=str(preset["example_dialogue"]),
        actions=_split_csv(str(preset["actions"])),
        anti_patterns=_split_csv(str(preset["anti_patterns"])),
        max_reply_chars=int(preset["max_reply_chars"]),
    )

    runtime = RuntimeFeatures(
        enable_time_awareness=_parse_bool(env.get("GF_ENABLE_TIME_AWARENESS", ""), True),
        enable_emoji=_parse_bool(env.get("GF_ENABLE_EMOJI", ""), True),
        enable_long_term_memory=_parse_bool(env.get("GF_ENABLE_MEMORY", ""), True),
        memory_file=Path(env.get("GF_MEMORY_FILE", "memory.json").strip()),
        history_file=Path(env.get("GF_HISTORY_FILE", "history.json").strip()),
        log_file=Path(env.get("GF_LOG_FILE", "girlfriend_chat.log").strip()),
        max_history_tokens=int(env.get("GF_MAX_HISTORY_TOKENS", "1500").strip()),
        retry_count=int(env.get("GF_RETRY_COUNT", "3").strip()),
        retry_backoff_seconds=float(env.get("GF_RETRY_BACKOFF", "1.0").strip()),
    )

    qq_allowed_users = {item for item in _split_csv(env.get("QQ_ALLOWED_USERS", "").strip())}
    ws_url = env.get("NAPCAT_WS_URL", "ws://127.0.0.1:6199/ws").strip()
    ws_host, ws_port, ws_path = _parse_ws_url(ws_url)
    qq = QQConfig(
        ws_url=ws_url,
        ws_host=ws_host,
        ws_port=ws_port,
        ws_path=ws_path,
        access_token=env.get("NAPCAT_ACCESS_TOKEN", "").strip() or None,
        allow_all_users=_parse_bool(env.get("QQ_ALLOW_ALL_USERS", ""), False),
        reply_self=_parse_bool(env.get("QQ_REPLY_SELF", ""), False),
        allowed_users=qq_allowed_users,
    )

    model_params = ModelParams(
        temperature=float(preset["temperature"]),
        top_p=float(preset["top_p"]),
        max_tokens=80,
        frequency_penalty=float(preset["frequency_penalty"]),
        presence_penalty=0.6,
    )

    return AppConfig(
        api_key=_require_env(env, "OPENAI_API_KEY"),
        model=env.get("OPENAI_MODEL", "gpt-5-mini").strip(),
        base_url=env.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
        app_mode=env.get("APP_MODE", "cli").strip().lower(),
        max_history=int(env.get("GF_MAX_HISTORY", "12").strip()),
        persona=persona,
        model_params=model_params,
        runtime=runtime,
        qq=qq,
    )
