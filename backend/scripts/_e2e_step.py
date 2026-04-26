"""分步 E2E 驱动：每次跑指定的 step（1..N），把结果写到 .e2e_state.json。
用法：python scripts/_e2e_step.py <step_name>
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any, Optional

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
STATE_FILE = Path(__file__).parent.parent / ".e2e_state.json"


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(s: dict) -> None:
    STATE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def headers(state: dict) -> dict:
    return {"Authorization": f"Bearer {state['token']}"} if state.get("token") else {}


def short(obj: Any, n: int = 400) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"...(+{len(s)-n})"


async def stream_chat(client: httpx.AsyncClient, state: dict, history: list[dict], conv_id: Optional[int]) -> dict:
    """发起 SSE，返回汇总：{conversation_id, reply, tools, cards, canvas, points, error}"""
    summary: dict = {"reply": "", "tools": [], "cards": [], "canvas": None, "points": 0,
                     "conversation_id": conv_id, "error": None, "raw_events": []}
    try:
        async with client.stream(
            "POST", "/agent/chat/stream",
            headers=headers(state),
            json={"messages": history, "conversation_id": conv_id},
            timeout=180,
        ) as r:
            if r.status_code >= 400:
                body = await r.aread()
                summary["error"] = f"HTTP {r.status_code}: {body.decode('utf-8', 'ignore')}"
                return summary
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
                    t = evt.get("type")
                    summary["raw_events"].append(t)
                    if t == "token":
                        summary["reply"] += evt.get("text", "")
                    elif t == "tool_call_start":
                        summary["tools"].append({"name": evt.get("name"), "args": evt.get("args")})
                    elif t == "card":
                        summary["cards"].append(evt.get("card"))
                    elif t == "canvas":
                        summary["canvas"] = evt.get("markdown")
                    elif t == "conversation_id":
                        summary["conversation_id"] = evt.get("id")
                    elif t == "points":
                        summary["points"] += evt.get("delta", 0)
    except Exception as e:  # noqa: BLE001
        summary["error"] = f"{type(e).__name__}: {e}"
    return summary


async def step_register(client, state):
    user = f"cli_{int(time.time())}"
    pw = "Test123!"
    r = await client.post("/auth/register", json={"username": user, "email": f"{user}@example.com", "password": pw})
    print(f"register: {r.status_code} {short(r.text, 200)}")
    r2 = await client.post("/auth/login", json={"username": user, "password": pw})
    print(f"login:    {r2.status_code} {short(r2.text, 200)}")
    j = r2.json()
    state.update({"user": user, "pw": pw, "token": j["access_token"], "user_id": j.get("user_id")})


async def step_home(client, state):
    r = await client.get("/me/home", headers=headers(state))
    print(f"GET /me/home  {r.status_code}")
    print(short(r.json(), 600))


async def step_chat_basic(client, state):
    """复现 你好 → 好的，验证 conversation_id 修复。"""
    history = [{"role": "user", "content": "你好"}]
    print("--- turn1: 你好 ---")
    s1 = await stream_chat(client, state, history, None)
    print(f"conv_id={s1['conversation_id']} reply_len={len(s1['reply'])} tools={[t['name'] for t in s1['tools']]} error={s1['error']}")
    print("reply:", short(s1["reply"], 300))
    history.append({"role": "assistant", "content": s1["reply"]})
    state["chat_basic_conv_id"] = s1["conversation_id"]

    history.append({"role": "user", "content": "好的"})
    print("\n--- turn2: 好的 ---")
    s2 = await stream_chat(client, state, history, s1["conversation_id"])
    print(f"conv_id={s2['conversation_id']} reply_len={len(s2['reply'])} tools={[t['name'] for t in s2['tools']]} error={s2['error']}")
    print("reply:", short(s2["reply"], 300))
    state["chat_basic_pass"] = s2["error"] is None and len(s2["reply"]) > 0


async def step_chat_quiz_card(client, state):
    """期望触发 show_quiz_card。"""
    msg = "请你现编一道关于 TCP 三次握手的单选题，用卡片形式给我做"
    history = [{"role": "user", "content": msg}]
    s = await stream_chat(client, state, history, None)
    print(f"conv_id={s['conversation_id']} tools={[t['name'] for t in s['tools']]} cards={[c.get('type') for c in s['cards']]} error={s['error']}")
    print("reply:", short(s["reply"], 300))
    state["quiz_card"] = s["cards"][0] if s["cards"] else None
    state["quiz_card_conv_id"] = s["conversation_id"]


async def step_quiz_submit(client, state):
    """对刚才 quiz card 提交一个答案，看链路是否通。"""
    card = state.get("quiz_card")
    if not card or card.get("type") != "quiz":
        print("SKIP: 上一步没生成 quiz card")
        return
    qid = card["question_id"]
    correct = card["answer"].upper()
    # 故意先错一次再答对，覆盖正/错两条路径
    wrong_letter = next((k for k in card["options"] if k != correct), correct)
    r1 = await client.post("/quiz/submit", headers=headers(state),
                           json={"question_id": qid, "user_answer": wrong_letter})
    print(f"submit wrong: {r1.status_code} {short(r1.json(), 300)}")
    r2 = await client.post("/quiz/submit", headers=headers(state),
                           json={"question_id": qid, "user_answer": correct})
    print(f"submit right: {r2.status_code} {short(r2.json(), 300)}")
    state["submit_qid"] = qid


async def step_chat_search_question(client, state):
    """期望触发 search_similar_questions + show_question_card。"""
    msg = "给我推一道 408 历年真题里关于二叉树遍历的题，展示出来我做下"
    history = [{"role": "user", "content": msg}]
    s = await stream_chat(client, state, history, None)
    print(f"tools={[t['name'] for t in s['tools']]} cards={[c.get('type') for c in s['cards']]} error={s['error']}")
    print("reply:", short(s["reply"], 300))
    state["question_card"] = next((c for c in s["cards"] if c.get("type") == "question"), None)


async def step_chat_compare(client, state):
    msg = "用对比表格帮我对比下进程和线程的区别"
    history = [{"role": "user", "content": msg}]
    s = await stream_chat(client, state, history, None)
    print(f"tools={[t['name'] for t in s['tools']]} cards={[c.get('type') for c in s['cards']]} error={s['error']}")
    print("reply:", short(s["reply"], 300))


async def step_chat_canvas(client, state):
    msg = "请你帮我把 OSI 七层模型完整梳理到右侧白板上，每层职责和协议都列清楚"
    history = [{"role": "user", "content": msg}]
    s = await stream_chat(client, state, history, None)
    print(f"tools={[t['name'] for t in s['tools']]} canvas_len={len(s['canvas'] or '')} error={s['error']}")
    print("reply:", short(s["reply"], 200))


async def step_quiz_endpoints(client, state):
    r = await client.get("/quiz/knowledge-points?subject=cn", headers=headers(state))
    j = r.json() if r.status_code < 400 else r.text
    print(f"GET knowledge-points cn: {r.status_code} count={len(j) if isinstance(j, list) else 'err'}")

    r = await client.get("/quiz/questions?page=1&page_size=3", headers=headers(state))
    print(f"GET questions: {r.status_code} {short(r.json(), 400)}")
    items = r.json().get("items") if r.status_code < 400 else []
    if items:
        qid = items[0]["id"]
        r = await client.get(f"/quiz/questions/{qid}", headers=headers(state))
        print(f"GET question/{qid}: {r.status_code} keys={list(r.json().keys()) if r.status_code<400 else 'err'}")


async def step_wrong_answers(client, state):
    r = await client.get("/quiz/wrong-answers?page=1&page_size=10", headers=headers(state))
    print(f"GET wrong-answers: {r.status_code} {short(r.json(), 500)}")


async def step_track(client, state):
    r = await client.get("/track/dashboard", headers=headers(state))
    print(f"GET dashboard: {r.status_code} {short(r.json(), 500)}")
    r = await client.get("/track/mastery", headers=headers(state))
    print(f"GET mastery: {r.status_code} {short(r.json(), 500)}")
    r = await client.get("/track/mastery-detail", headers=headers(state))
    print(f"GET mastery-detail: {r.status_code} {short(r.json(), 500)}")


async def step_points(client, state):
    r = await client.get("/points/me", headers=headers(state))
    print(f"GET points/me: {r.status_code} {short(r.json(), 400)}")


async def step_conversations(client, state):
    r = await client.get("/conversations?limit=20", headers=headers(state))
    print(f"GET conversations: {r.status_code}")
    convs = r.json() if r.status_code < 400 else []
    print(f"  count={len(convs)}")
    for c in convs[:3]:
        print(f"  id={c['id']} title={c.get('title')} updated_at={c.get('updated_at')}")
    if convs:
        cid = convs[0]["id"]
        r = await client.get(f"/conversations/{cid}", headers=headers(state))
        j = r.json() if r.status_code < 400 else r.text
        msgs = j.get("messages", []) if isinstance(j, dict) else []
        print(f"GET conversations/{cid}: {r.status_code} msgs={len(msgs)} roles={[m['role'] for m in msgs]}")


STEPS = {
    "register": step_register,
    "home": step_home,
    "chat_basic": step_chat_basic,
    "chat_quiz_card": step_chat_quiz_card,
    "quiz_submit": step_quiz_submit,
    "chat_search_question": step_chat_search_question,
    "chat_compare": step_chat_compare,
    "chat_canvas": step_chat_canvas,
    "quiz_endpoints": step_quiz_endpoints,
    "wrong_answers": step_wrong_answers,
    "track": step_track,
    "points": step_points,
    "conversations": step_conversations,
}


async def main():
    if len(sys.argv) < 2:
        print("usage: python scripts/_e2e_step.py <step>")
        print("steps:", list(STEPS.keys()))
        return
    name = sys.argv[1]
    if name not in STEPS:
        print(f"unknown step: {name}")
        return
    state = load_state()
    async with httpx.AsyncClient(base_url=BASE, timeout=180) as client:
        try:
            await STEPS[name](client, state)
        finally:
            save_state(state)


if __name__ == "__main__":
    asyncio.run(main())
