"""验证卡片 + AI 给积分。

场景：让 AI 现编一道题并展示为 quiz card，然后用户"答对"，AI 应该给积分。
"""
import asyncio
import time
import httpx

BASE = "http://127.0.0.1:8000/api/v1"
USER = f"card_{int(time.time())}"
EMAIL = f"{USER}@example.com"
PW = "testpw123"


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=180) as c:
        await c.post("/auth/register", json={"username": USER, "email": EMAIL, "password": PW})
        r = await c.post("/auth/login", json={"username": USER, "password": PW})
        token = r.json()["access_token"]
        H = {"Authorization": f"Bearer {token}"}

        # 第 1 轮：明确请求现场出一道题
        r = await c.post("/agent/chat", headers=H, json={
            "messages": [{
                "role": "user",
                "content": "给我出一道 TCP 三次握手的单选题，直接用卡片形式给我答，我要练手"
            }]
        })
        j1 = r.json()
        print("--- TURN 1 ---")
        print("tool_calls:", [tc["tool_name"] for tc in j1["tool_calls"]])
        for i, tc in enumerate(j1["tool_calls"]):
            print(f"  #{i} {tc['tool_name']} args={str(tc['tool_args'])[:150]}")
            print(f"     result={str(tc.get('result'))[:300]}")
        print("cards:", len(j1.get("cards", [])))
        for card in j1.get("cards", []):
            print(f"  [{card['type']}] ", end="")
            if card["type"] == "quiz":
                print(f"q#{card['question_id']} stem={card['stem'][:50]}  answer={card['answer']}")
            elif card["type"] == "question":
                print(f"q#{card['question_id']} is_real={card.get('is_real_exam')}")
            elif card["type"] == "compare":
                print(f"title={card.get('title')}")
        print("reply:", j1["reply"][:200])
        print("points_awarded (turn1):", j1["points_awarded"])
        conv_id = j1["conversation_id"]

        # 如果有 quiz 卡片，模拟用户答对并走 /quiz/answers
        quiz_cards = [c for c in j1.get("cards", []) if c["type"] == "quiz"]
        if quiz_cards:
            qc = quiz_cards[0]
            ans_resp = await c.post("/quiz/submit", headers=H, json={
                "question_id": qc["question_id"],
                "user_answer": qc["answer"],
                "time_spent_sec": 8,
            })
            print("\n--- 用户通过卡片答题（答对） ---")
            print(ans_resp.status_code, ans_resp.json())

            # 第 2 轮：告诉 AI 用户答对了，看 AI 会不会给积分
            r = await c.post("/agent/chat", headers=H, json={
                "conversation_id": conv_id,
                "messages": [
                    {"role": "user", "content": "给我出一道 TCP 三次握手的单选题，直接用卡片形式给我答，我要练手"},
                    {"role": "assistant", "content": j1["reply"]},
                    {"role": "user", "content": f"我选了 {qc['answer']}，应该对吧？"},
                ]
            })
            j2 = r.json()
            print("\n--- TURN 2 ---")
            print("reply:", j2["reply"][:300])
            print("points_awarded (turn2):", j2["points_awarded"])

        # 查积分余额
        r = await c.get("/points/me", headers=H)
        print("\n--- /points/me ---")
        print(r.json())

        # 查错题/答题历史（这次应该有一条）
        r = await c.get("/quiz/wrong-answers", headers=H)
        print("\n--- /quiz/wrong-answers ---")
        print(r.status_code, r.json() if r.status_code == 200 else r.text)


asyncio.run(main())
