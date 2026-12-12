"""명령줄: python -m toon <명령>"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

from .config import load_config


def _github_output(**values) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


def main(argv: list[str] | None = None) -> int:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    parser = argparse.ArgumentParser(prog="python -m toon", description="인스타툰 자동 생성/게시")
    parser.add_argument("--config", type=Path, default=None, help="config.yaml 경로")
    sub = parser.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="오늘의 툰 생성 (소재→대본→그림→슬라이드)")
    g.add_argument("--date", type=date.fromisoformat, default=None, help="YYYY-MM-DD (기본: 오늘, 한국 시간)")

    p = sub.add_parser("publish", help="생성된 툰을 인스타에 게시")
    p.add_argument("post_dir", type=Path)
    p.add_argument("--base-url", default=None, help="이미지 공개 URL 앞부분 (예: https://raw.githubusercontent.com/<user>/<repo>/<sha>)")

    c = sub.add_parser("character", help="캐릭터 레퍼런스 시트 후보 생성")
    c.add_argument("-n", type=int, default=3)

    sub.add_parser("demo", help="API 없이 샘플 슬라이드 렌더링 (레이아웃 확인용)")
    sub.add_parser("whoami", help="인스타 토큰 확인")

    r = sub.add_parser("refresh-token", help="인스타 장기 토큰 60일 연장")
    r.add_argument("--out", type=Path, required=True, help="새 토큰을 쓸 파일 (로그에 찍지 않음)")

    sub.add_parser("telegram-setup", help="봇에게 메시지를 보낸 뒤 실행 → chat id 확인 + 테스트 메시지")

    nt = sub.add_parser("notify", help="텔레그램으로 알림 보내기 (설정 없으면 조용히 넘어감)")
    nt.add_argument("text")

    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.cmd == "generate":
        from .pipeline import generate

        post_dir = generate(cfg, args.date)
        _github_output(post_dir=post_dir.relative_to(cfg.root).as_posix())

    elif args.cmd == "publish":
        from .pipeline import publish

        post_dir = args.post_dir if args.post_dir.is_absolute() else cfg.root / args.post_dir
        publish(cfg, post_dir, args.base_url or cfg.raw_base_url)

    elif args.cmd == "character":
        from .artist import make_character_sheet

        out = cfg.root / "assets" / "character_candidates"
        make_character_sheet(cfg, out, args.n)
        print(f"마음에 드는 후보를 {cfg.character_sheet.relative_to(cfg.root)} 로 복사하세요.")

    elif args.cmd == "demo":
        from .pipeline import demo

        for path in demo(cfg):
            print(path.relative_to(cfg.root))

    elif args.cmd == "whoami":
        from .instagram import Instagram

        print(Instagram(cfg.ig_api_version).me())

    elif args.cmd == "refresh-token":
        from .instagram import Instagram

        token, expires_in = Instagram(cfg.ig_api_version).refresh_token()
        args.out.write_text(token, encoding="utf-8")
        print(f"토큰 갱신 완료: {expires_in // 86400}일 유효")

    elif args.cmd == "telegram-setup":
        from .telegram import Telegram, find_chat_ids

        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        if not token:
            print("TELEGRAM_BOT_TOKEN 을 .env 에 넣고 다시 실행하세요.")
            return 1
        chats = find_chat_ids(token)
        if not chats:
            print("받은 메시지가 없어요. 텔레그램에서 봇에게 아무 말이나 보낸 뒤 다시 실행하세요.")
            return 1
        for chat in chats:
            print(f"TELEGRAM_CHAT_ID={chat['chat_id']}  ({chat['name']})")
            Telegram(token, chat["chat_id"]).send_text("인스타툰 봇 연결 완료! 매일 여기로 미리보기를 보낼게요.")

    elif args.cmd == "notify":
        from .telegram import Telegram

        if tg := Telegram.from_env():
            tg.send_text(args.text)

    return 0


if __name__ == "__main__":
    sys.exit(main())
