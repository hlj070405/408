"""验证积分 + 对话 API。用已有用户 mvp_1777038422。"""
import asyncio
import httpx

BASE = "http://127.0.0.1:8000/api/v1"


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=60) as c:
        r = await c.post("/auth/login", json={
            "username": "mvp_1777038422", "password": "testpw123"
        })
        token = r.json()["access_token"]
        H = {"Authorization": f"Bearer {token}"}

        # 1) 对话列表（应该有之前的聊天）
        r = await c.get("/conversations", headers=H)
        print("--- /conversations ---")
        print(r.status_code, r.json())

        # 2) 对话详情
        if r.status_code == 200 and r.json():
            cid = r.json()[0]["id"]
            r2 = await c.get(f"/conversations/{cid}", headers=H)
            print(f"\n--- /conversations/{cid} ---")
            d = r2.json()
            print("title:", d.get("title"))
            print("messages count:", len(d.get("messages", [])))
            for m in d.get("messages", [])[:3]:
                print(f"  [{m['role']}] {m['content'][:80]}...")

        # 3) 取一道题，提交答案（答对得分）
        r3 = await c.get("/quiz/questions", params={"page_size": 1}, headers=H)
        if r3.status_code == 200 and r3.json()["items"]:
            q = r3.json()["items"][0]
            qid = q["id"]
            print(f"\n--- 取题 #{qid} ---")
            r4 = await c.get(f"/quiz/questions/{qid}", headers=H)
            qd = r4.json()
            correct = qd.get("answer", "A").strip().upper() or "A"
            # 故意答对
            r5 = await c.post("/quiz/answers", headers=H, json={
                "question_id": qid, "user_answer": correct, "time_spent_sec": 10,
            })
            print("submit:", r5.status_code, r5.json())

        # 4) 积分余额
        r6 = await c.get("/points/me", headers=H)
        print("\n--- /points/me ---")
        print(r6.status_code)
        print(r6.json())


asyncio.run(main())
