"""命令行实时测试 AI 聊天 SSE 流。

用法：
    # 用已有账号交互式聊天
    python scripts/chat_cli.py --user youruser --password yourpw

    # 一次性发一条消息（适合自动化）
    python scripts/chat_cli.py --user u --password p --once "你好"

    # 复现"第一次说你好后第二次卡住"的 bug
    python scripts/chat_cli.py --user u --password p --replay

    # 不登录（匿名模式，不会持久化对话）
    python scripts/chat_cli.py --anon
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from typing import Optional

import httpx

BASE = "http://127.0.0.1:8000/api/v1"


def _print_event(evt: dict) -> None:
    """把一个 SSE 事件以可读形式打印出来。"""
    t = evt.get("type")
    if t == "token":
        sys.stdout.write(evt.get("text", ""))
        sys.stdout.flush()
    elif t == "reasoning":
        sys.stdout.write(f"\033[90m{evt.get('text', '')}\033[0m")
        sys.stdout.flush()
    elif t == "tool_call_start":
        print(f"\n\033[36m[tool→ {evt.get('name')} args={evt.get('args')}]\033[0m")
    elif t == "tool_call_end":
        out = evt.get("output", "")
        s = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
        if len(s) > 200:
            s = s[:200] + "...(truncated)"
        print(f"\033[36m[tool← {evt.get('name')} {s}]\033[0m")
    elif t == "card":
        print(f"\n\033[35m[card] {json.dumps(evt.get('card'), ensure_ascii=False)[:200]}\033[0m")
    elif t == "canvas":
        md = evt.get("markdown", "")
        print(f"\n\033[33m[canvas update {len(md)} chars]\033[0m")
    elif t == "conversation_id":
        print(f"\033[32m[conversation_id={evt.get('id')}]\033[0m")
    elif t == "points":
        print(f"\n\033[32m[+{evt.get('delta')} 积分: {evt.get('reason')}]\033[0m")
    elif t == "warn":
        print(f"\n\033[31m[warn] {evt.get('msg')}\033[0m")
    elif t == "end":
        print()  # newline
    else:
        print(f"\n[{t}] {evt}")


async def stream_once(
    client: httpx.AsyncClient,
    headers: dict,
    history: list[dict],
    conversation_id: Optional[int],
) -> tuple[Optional[int], str]:
    """发一次 /agent/chat/stream，把流式 token 拼成完整 reply 返回。

    返回 (新的 conversation_id, assistant_full_reply)
    """
    payload = {
        "messages": history,
        "conversation_id": conversation_id,
    }
    t0 = time.monotonic()
    full_reply = ""
    new_conv_id = conversation_id

    async with client.stream(
        "POST", "/agent/chat/stream", headers=headers, json=payload, timeout=180
    ) as r:
        if r.status_code >= 400:
            body = await r.aread()
            print(f"\n\033[31m[HTTP {r.status_code}] {body.decode('utf-8', 'ignore')}\033[0m")
            return conversation_id, ""

        buffer = ""
        async for chunk in r.aiter_text():
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.rstrip("\r")
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if not raw:
                    continue
                try:
                    evt = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if evt.get("type") == "token":
                    full_reply += evt.get("text", "")
                if evt.get("type") == "conversation_id":
                    new_conv_id = evt.get("id")
                _print_event(evt)

    dt = (time.monotonic() - t0) * 1000
    print(f"\033[90m[done {dt:.0f}ms]\033[0m")
    return new_conv_id, full_reply


async def login(client: httpx.AsyncClient, user: str, pw: str) -> str:
    r = await client.post("/auth/login", json={"username": user, "password": pw})
    if r.status_code != 200:
        # 自动注册
        print(f"[login failed: {r.status_code}], 尝试注册新账号 {user}...")
        rr = await client.post(
            "/auth/register",
            json={"username": user, "email": f"{user}@cli.test", "password": pw},
        )
        if rr.status_code >= 400:
            raise RuntimeError(f"register failed: {rr.status_code} {rr.text}")
        r = await client.post("/auth/login", json={"username": user, "password": pw})
        r.raise_for_status()
    return r.json()["access_token"]


async def interactive(
    client: httpx.AsyncClient, headers: dict, conversation_id: Optional[int]
) -> None:
    history: list[dict] = []
    print("\033[1m交互模式：直接输入消息回车发送；输入 /new 开新会话；/q 退出。\033[0m")
    while True:
        try:
            user_text = input("\n\033[1myou>\033[0m ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not user_text:
            continue
        if user_text in ("/q", "/quit", "/exit"):
            return
        if user_text == "/new":
            history = []
            conversation_id = None
            print("\033[33m[已开新会话]\033[0m")
            continue

        history.append({"role": "user", "content": user_text})
        print("\033[1mai>\033[0m ", end="", flush=True)
        conversation_id, reply = await stream_once(client, headers, history, conversation_id)
        history.append({"role": "assistant", "content": reply})


async def replay_bug(client: httpx.AsyncClient, headers: dict) -> None:
    """复现：第一次说"你好"，AI 回应；第二次说"好的"，看是否 404 或卡住。"""
    print("\033[1m=== Replay: 你好 → 好的 ===\033[0m\n")
    history: list[dict] = [{"role": "user", "content": "你好"}]
    print("\033[1m[turn1] you>\033[0m 你好")
    print("\033[1m[turn1] ai>\033[0m  ", end="", flush=True)
    conv_id, reply = await stream_once(client, headers, history, None)
    history.append({"role": "assistant", "content": reply})

    print(f"\n--- 第一轮结束 conversation_id={conv_id} ---\n")
    history.append({"role": "user", "content": "好的"})
    print("\033[1m[turn2] you>\033[0m 好的")
    print("\033[1m[turn2] ai>\033[0m  ", end="", flush=True)
    conv_id, reply = await stream_once(client, headers, history, conv_id)
    print("\n=== Replay 结束 ===")


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--user", default=None)
    p.add_argument("--password", default=None)
    p.add_argument("--anon", action="store_true", help="匿名模式（不登录）")
    p.add_argument("--once", default=None, help="一次性发一条消息后退出")
    p.add_argument("--replay", action="store_true", help="复现 你好→好的 的 bug")
    p.add_argument("--base", default=BASE)
    args = p.parse_args()

    async with httpx.AsyncClient(base_url=args.base, timeout=180) as client:
        headers: dict = {}
        if not args.anon:
            if not args.user or not args.password:
                print("匿名请加 --anon；或同时提供 --user/--password")
                return
            token = await login(client, args.user, args.password)
            headers = {"Authorization": f"Bearer {token}"}
            print(f"\033[32m[logged in as {args.user}]\033[0m")

        if args.replay:
            await replay_bug(client, headers)
        elif args.once:
            history = [{"role": "user", "content": args.once}]
            print(f"\033[1myou>\033[0m {args.once}")
            print("\033[1mai>\033[0m  ", end="", flush=True)
            await stream_once(client, headers, history, None)
        else:
            await interactive(client, headers, None)


if __name__ == "__main__":
    asyncio.run(main())
