"""MVP smoke test：注册 → 登录 → 首页 → 聊天（触发 dispatch_memory）→ 检查档案/对话持久化。"""
import asyncio
import time
import httpx

BASE = "http://127.0.0.1:8000/api/v1"
USER = f"mvp_{int(time.time())}"
PW = "testpw123"
EMAIL = f"{USER}@example.com"


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=180) as c:
        # 1) 注册
        r = await c.post("/auth/register", json={
            "username": USER, "email": EMAIL, "password": PW
        })
        print("register:", r.status_code, r.json() if r.status_code < 400 else r.text)

        # 2) 登录
        r = await c.post("/auth/login", json={"username": USER, "password": PW})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        H = {"Authorization": f"Bearer {token}"}

        # 3) 首页（新用户应该看到默认 greeting + 空统计）
        r = await c.get("/me/home", headers=H)
        print("\n/me/home (fresh):", r.status_code)
        print(r.json())

        # 4) 第 1 轮 - 暴露 TCP 薄弱
        turn1_user = "我TCP三次握手老是搞混，每次考试都错。帮我理清下思路"
        r = await c.post("/agent/chat", headers=H, json={
            "messages": [{"role": "user", "content": turn1_user}]
        })
        assert r.status_code == 200, r.text
        j1 = r.json()
        print("\n[turn1] tool_calls:", [tc["tool_name"] for tc in j1["tool_calls"]])
        print("[turn1] reply (head):", j1["reply"][:150])
        conv_id = j1["conversation_id"]

        # 5) 第 2 轮 - 明确请求保存记忆
        turn2_user = (
            "哦原来如此！SYN握手的原理我get了。对了我目标是408上130分，距离考试还有5个月。"
            "先帮我保存下记忆吧，以后你能知道这些就好"
        )
        r = await c.post("/agent/chat", headers=H, json={
            "conversation_id": conv_id,
            "messages": [
                {"role": "user", "content": turn1_user},
                {"role": "assistant", "content": j1["reply"]},
                {"role": "user", "content": turn2_user},
            ]
        })
        assert r.status_code == 200, r.text
        j2 = r.json()
        print("\n[turn2] tool_calls:", [tc["tool_name"] for tc in j2["tool_calls"]])
        print("[turn2] reply (head):", j2["reply"][:200])

        # 6) 等后台 memory worker 跑完（实测 ~40s）
        print("\n等待后台 memory worker (60s)...")
        await asyncio.sleep(60)

        # 6) 再查首页，看 profile 是否被 AI 更新
        r = await c.get("/me/home", headers=H)
        print("\n/me/home (after memory):", r.status_code)
        print(r.json())


if __name__ == "__main__":
    asyncio.run(main())
