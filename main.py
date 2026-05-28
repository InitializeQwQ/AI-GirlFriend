from ai_girlfriend.config import AppConfig, load_config
from ai_girlfriend.qq_onebot import OneBotQQBridge
from ai_girlfriend.service import AIGirlfriendService


def run_cli(service: AIGirlfriendService) -> None:
    session_id = "cli-user"
    print("=" * 32)
    print("AI 女友已启动，输入 /reset 清空当前历史，输入 /reset_all 全部清空，输入 /exit 退出")
    print("=" * 32)

    while True:
        user_text = input("\n你: ").strip()
        if user_text.lower() == "/exit":
            print(f"\n{service.config.persona.name}: 唔...那你早点回来找我呀~")
            return
        if user_text.lower() == "/reset":
            service.reset_history(session_id)
            print(f"{service.config.persona.name}: 好呀，刚刚那些我先忘掉啦，我们重新开始~")
            continue
        if user_text.lower() == "/reset_all":
            service.reset_all()
            print(f"{service.config.persona.name}: 好哦，我把聊天记录和记忆都清空啦，我们像第一次认识一样重新开始吧~")
            continue
        if not user_text:
            continue

        reply = service.chat(session_id, user_text)
        print(f"{service.config.persona.name}: {reply}")


def run_qq(config: AppConfig, service: AIGirlfriendService) -> None:
    bridge = OneBotQQBridge(config=config, service=service)
    bridge.run_forever()


def main() -> None:
    config = load_config()
    service = AIGirlfriendService(config)

    if config.app_mode == "qq":
        run_qq(config, service)
        return

    run_cli(service)


if __name__ == "__main__":
    main()
