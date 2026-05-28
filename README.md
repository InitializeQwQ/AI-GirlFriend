# AI 女友

这是一个可本地运行的 AI 女友项目，支持两种使用方式：

- `cli`：在终端里直接聊天
- `qq`：通过 `NapCat + OneBot` 反向 WebSocket 接入个人 QQ 私聊

项目内置人格预设、恋爱关系提示、情绪值、长期记忆、历史持久化、时间感知、自动重试和日志记录。

## 项目结构

```text
.
├── ai_girlfriend
│   ├── client.py
│   ├── config.py
│   ├── persona.py
│   ├── qq_onebot.py
│   └── service.py
├── .env
├── environment.yml
├── main.py
├── memory.json
└── requirements.txt
```

## 环境安装

```bash
conda env create -f environment.yml
conda activate ai-girlfriend
```

如果你已经创建过环境，后续只需要：

```bash
conda activate ai-girlfriend
```

如果依赖有更新，执行：

```bash
pip install -r requirements.txt
```

## 快速开始

1. 直接编辑项目根目录下的 `.env`

最少要填：

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OPENAI_BASE_URL`
- `APP_MODE`

2. 启动：

```bash
python main.py
```

3. 如果你只是先验证模型调用是否正常，建议先用：

```env
APP_MODE=cli
```

确认终端模式能正常对话后，再切到 QQ 模式，这样排查会简单很多。

## `.env` 参数说明

### 模型相关

- `OPENAI_API_KEY`
  用于调用模型接口的密钥，必填。
  如果这是第三方 OpenAI 兼容站点提供的 key，就填该站点给你的 key。

- `OPENAI_MODEL`
  模型名称，例如 `gpt-5-mini`、`deepseek-v4-flash`。
  这个值会直接传给 `client.chat.completions.create(...)`。

- `OPENAI_BASE_URL`
  OpenAI 兼容接口地址。官方接口一般是 `https://api.openai.com/v1`，第三方兼容站点则填对应地址。
  如果你使用代理站或聚合平台，这里通常不是官方地址。

示例：

```env
OPENAI_API_KEY=sk-xxxxxxxx
OPENAI_MODEL=gpt-5-mini
OPENAI_BASE_URL=https://api.openai.com/v1
```

### 运行模式

- `APP_MODE`
  启动模式。
  可选值：`cli`、`qq`
  
  说明：
  - `cli`：在终端中输入消息，适合本地调试
  - `qq`：通过 NapCat 反向 WebSocket 接入个人 QQ 私聊

- `GF_STYLE_PRESET`
  人格预设开关。
  可选值：`活泼型`、`温柔型`、`傲娇型`、`高冷型`

说明：
- 每个预设在代码里都带一整套名字、年龄、背景、动作词、反模式、回复风格和模型参数。
- 切换人格预设后，会自动清空当前模式对应的历史文件，避免旧人格上下文串进来。

### 会话与行为

- `GF_MAX_HISTORY`
  单个会话保留的最大消息条数上限。
  超过后会从最早消息开始裁剪。
  值越大，上下文越完整，但也更容易增加模型输入成本。

- `GF_MAX_HISTORY_TOKENS`
  单个会话允许保留的近似 token 上限。
  超过后也会裁剪旧消息。
  如果你发现回复越来越慢，或者模型上下文成本太高，可以适当调低。

- `GF_ENABLE_TIME_AWARENESS`
  是否启用时间感知。
  `true` 时，模型会根据早上、中午、晚上、深夜调整语气。

- `GF_ENABLE_EMOJI`
  是否启用结尾 emoji 追加逻辑。
  打开后，系统会在部分回复结尾追加少量 emoji，让聊天更像日常对话。

- `GF_ENABLE_MEMORY`
  是否启用长期记忆。
  `true` 时，会把“我叫…”、“我喜欢…”这类信息写入 `memory.json`。
  如果你不想保留长期偏好，可以关闭。

- `GF_MEMORY_FILE`
  长期记忆文件路径。默认 `memory.json`。
  记录的是从聊天中抽取出来的简单事实，不是完整对话历史。

- `GF_HISTORY_FILE`
  历史记录文件基名。默认 `history.json`。

说明：
- 实际运行时会按模式拆分保存：
  - `history_cli.json`
  - `history_qq.json`
- `cli` 和 `qq` 不共用历史。

- `GF_LOG_FILE`
  聊天日志文件路径。默认 `girlfriend_chat.log`。
  会记录聊天过程和错误信息，适合排查问题。

- `GF_RETRY_COUNT`
  模型请求失败时的重试次数。
  如果模型接口偶尔超时或返回空内容，可以靠这个做自动补救。

- `GF_RETRY_BACKOFF`
  重试退避的基础秒数。后续重试会按指数退避增长。
  值越大，失败后等待越久，但也更稳。

典型配置：

```env
GF_MAX_HISTORY=12
GF_MAX_HISTORY_TOKENS=1500
GF_ENABLE_TIME_AWARENESS=true
GF_ENABLE_EMOJI=true
GF_ENABLE_MEMORY=true
GF_MEMORY_FILE=memory.json
GF_HISTORY_FILE=history.json
GF_LOG_FILE=girlfriend_chat.log
GF_RETRY_COUNT=3
GF_RETRY_BACKOFF=1.0
```

### QQ 接入相关

- `NAPCAT_WS_URL`
  反向 WebSocket 地址。
  当前项目里，这个地址是“你的 Python 程序监听的地址”，NapCat 会主动连过来。
  例如：`ws://127.0.0.1:6199/ws`

- `NAPCAT_ACCESS_TOKEN`
  NapCat 反向 WebSocket 连接用的 token。
  NapCat WebUI 里配置的 token 必须和这里一致。
  当前项目会在服务端校验这个 token，不一致会拒绝连接。

- `QQ_ALLOW_ALL_USERS`
  是否允许所有私聊用户触发回复。
  `true`：所有私聊用户都可对话
  `false`：只允许 `QQ_ALLOWED_USERS` 白名单

- `QQ_REPLY_SELF`
  是否处理自己账号发出的消息。
  一般保持 `false`。

- `QQ_ALLOWED_USERS`
  白名单 QQ 号列表，多个用英文逗号分隔。
  例如：`12345678,87654321`

说明：
- 当 `QQ_ALLOW_ALL_USERS=true` 时，白名单会被忽略。
- 当 `QQ_ALLOW_ALL_USERS=false` 且 `QQ_ALLOWED_USERS=` 为空时，任何人都不会触发回复。

典型配置：

```env
NAPCAT_WS_URL=ws://127.0.0.1:6199/ws
NAPCAT_ACCESS_TOKEN=your_reverse_ws_token
QQ_ALLOW_ALL_USERS=false
QQ_REPLY_SELF=false
QQ_ALLOWED_USERS=12345678
```

### 推荐配置示例

如果你只想先在终端试用：

```env
APP_MODE=cli
GF_STYLE_PRESET=温柔型
GF_ENABLE_MEMORY=true
```

如果你只想让一个自己的测试号能私聊：

```env
APP_MODE=qq
GF_STYLE_PRESET=傲娇型
NAPCAT_WS_URL=ws://127.0.0.1:6199/ws
NAPCAT_ACCESS_TOKEN=your_reverse_ws_token
QQ_ALLOW_ALL_USERS=false
QQ_ALLOWED_USERS=12345678
```

如果你想让所有给这个 QQ 发私聊的人都能触发：

```env
APP_MODE=qq
QQ_ALLOW_ALL_USERS=true
QQ_ALLOWED_USERS=
```

## 人格预设说明

- `活泼型`
  更主动、更黏人、更会接梗，适合想要热闹一点、反应快一点的聊天体验。

- `温柔型`
  更安抚、更体贴、更会哄人，适合偏陪伴、偏恋爱照顾感的风格。

- `傲娇型`
  嘴硬心软、轻微吃醋、会拉扯，适合想要一点别扭感和恋爱张力。

- `高冷型`
  说话克制、慢热、简短，但会在细节里表现偏爱，适合更成熟的风格。

## 终端模式

`.env` 里设置：

```env
APP_MODE=cli
```

启动：

```bash
python3 main.py
```

启动后会进入一个持续会话，默认会记住你最近几轮聊天内容。重启程序后，也会从 `history_cli.json` 中恢复。

终端指令：

- `/reset`
  清空当前 CLI 会话历史，只影响 `history_cli.json`

- `/exit`
  退出程序

## QQ 模式

`.env` 里设置：

```env
APP_MODE=qq
NAPCAT_WS_URL=ws://127.0.0.1:6199/ws
NAPCAT_ACCESS_TOKEN=your_reverse_ws_token
QQ_ALLOW_ALL_USERS=false
QQ_ALLOWED_USERS=12345678
```

### NapCat 配置方式

该部分请参考以下文档：
- NapCat Guide：<https://napneko.github.io/guide/start-install>
- NapCat OneBot 配置：<https://napneko.github.io/config/basic>

在 NapCat WebUI 中：

1. 打开网络配置
2. 新建 `WebSocket 客户端`
3. URL 填 `ws://127.0.0.1:6199/ws` 这样的格式
4. 将生成的token赋值给 `.env` 的 `NAPCAT_ACCESS_TOKEN`
5. 保存并启用

然后启动本项目：

```bash
python main.py
```

程序启动后会：

- 启动本地反向 WebSocket 服务
- 等待 NapCat 主动连接
- 接收 OneBot 私聊事件
- 调用模型生成回复
- 通过 `send_private_msg` 回发到 QQ

如果连接成功，后续你不需要在终端里再手动输入消息，直接在 QQ 私聊里聊天即可。

### QQ 模式下怎么聊天

- 直接用 QQ 私聊这个账号
- 程序只处理私聊消息，不处理群消息
- QQ 中同样支持 `/reset`
- 当前不会处理图片、语音、表情包解析或群消息

`/reset` 的效果：

- 只清空当前 QQ 联系人的上下文
- 只影响 `history_qq.json`
- 不影响其他 QQ 号的历史

不同 QQ 号之间的上下文是隔离的：

- `QQ A` 的聊天历史不会串到 `QQ B`
- 白名单和允许范围判断也是按 `user_id` 做的

## 历史与记忆

项目有两套本地数据：

- `memory.json`
  长期记忆，保存用户偏好和简单事实，例如喜欢什么、叫什么

- `history_cli.json` / `history_qq.json`
  会话历史，保存最近的实际对话内容和情绪值

历史清空规则：

- 切换 `APP_MODE`：不会清空，只是切到另一个模式自己的历史文件
- 切换 `GF_STYLE_PRESET`：会清空当前模式对应的历史
- 手动 `/reset`：只清空当前会话

## 日志

聊天日志默认写入：

```text
girlfriend_chat.log
```

日志内容包括：

- 会话 ID
- 当前情绪值
- 用户消息
- AI 回复
- 模型错误信息

如果你遇到“QQ 已连接但不回复”或“模型调用失败”，先看这个日志文件，通常能很快定位是连接问题、权限问题还是模型接口问题。

## 常见使用方法

- 想快速测试模型是否正常：
  先用 `APP_MODE=cli`

- 想隔离测试某个 QQ 号：
  设 `QQ_ALLOW_ALL_USERS=false`，再填 `QQ_ALLOWED_USERS`

- 想让她更换性格：
  改 `GF_STYLE_PRESET`，然后重启服务

- 想让她忘掉当前聊天：
  发 `/reset`

- 想完全关闭长期记忆：
  设 `GF_ENABLE_MEMORY=false`

- 想让两个模式互不干扰：
  当前已经默认隔离，分别使用 `history_cli.json` 和 `history_qq.json`

- 想临时不让任何 QQ 用户触发：
  设 `QQ_ALLOW_ALL_USERS=false`，并把 `QQ_ALLOWED_USERS` 留空

- 想换一种女友性格重新开始聊：
  改 `GF_STYLE_PRESET`，重启后会自动清空当前模式对应的历史

## 常见问题

- 为什么切换人格后之前的聊天没了？
  因为当前实现会在 `GF_STYLE_PRESET` 变化时清空当前模式的历史，避免旧人格上下文污染新人格。

- 为什么 CLI 和 QQ 的聊天记录不共享？
  因为这两个模式的使用场景不同，当前项目会分别保存到 `history_cli.json` 和 `history_qq.json`。

- 为什么 QQ 不回复？
  先检查：
  - `APP_MODE` 是否为 `qq`
  - NapCat 是否已连接到 `NAPCAT_WS_URL`
  - `NAPCAT_ACCESS_TOKEN` 是否一致
  - `QQ_ALLOW_ALL_USERS` 和 `QQ_ALLOWED_USERS` 是否拦住了当前账号
  - 模型配置是否可正常调用

- 为什么 `/reset` 之后还记得我的偏好？
  因为 `/reset` 清的是会话历史，不是长期记忆。长期记忆保存在 `GF_MEMORY_FILE` 指向的文件里。

- 如何彻底“重新开始”？
  可以用三种方式：
  - 发送 `/reset` 清当前会话历史
  - 删除 `history_cli.json` 或 `history_qq.json`
  - 删除 `memory.json`，连长期记忆一起清空

## 已知限制

- 目前只处理私聊文本消息
- 长期记忆是规则抽取，不是完整知识库
- 没有实现语音、图片、面板和管理后台
- 个人 QQ 接入依赖第三方兼容层，不保证长期稳定
