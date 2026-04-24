"""对比 SiliconFlow Qwen3-Embedding-8B 与 DashScope text-embedding-v4 的向量兼容性。"""
import asyncio
import math
import httpx

SF_KEY = "sk-brfzfkotdmacvxjrvgrcfiriubkrrbxsvmohftkhywybbuzy"
SF_URL = "https://api.siliconflow.cn/v1/embeddings"

DS_KEY = "sk-3daba563f058452498f8517533578ca3"
DS_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"

DIM = 1024
TEST_TEXTS = [
    "什么是操作系统的进程调度？",
    "TCP三次握手的过程是什么？",
    "B+树和B树的区别",
]


async def get_embedding(client, url, key, model, text, dim):
    payload = {"model": model, "input": text, "dimensions": dim}
    resp = await client.post(url, headers={"Authorization": f"Bearer {key}"}, json=payload)
    resp.raise_for_status()
    return resp.json()["data"][0]["embedding"]


def cosine_sim(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0


async def main():
    async with httpx.AsyncClient(timeout=30) as client:
        for text in TEST_TEXTS:
            sf_vec = await get_embedding(client, SF_URL, SF_KEY, "Qwen/Qwen3-Embedding-8B", text, DIM)
            ds_v3 = await get_embedding(client, DS_URL, DS_KEY, "text-embedding-v3", text, DIM)
            ds_v4 = await get_embedding(client, DS_URL, DS_KEY, "text-embedding-v4", text, DIM)

            sim_v3 = cosine_sim(sf_vec, ds_v3)
            sim_v4 = cosine_sim(sf_vec, ds_v4)

            print(f"文本: {text}")
            print(f"  SF(Qwen3-Emb-8B) vs DS(v3): cosine = {sim_v3:.6f}")
            print(f"  SF(Qwen3-Emb-8B) vs DS(v4): cosine = {sim_v4:.6f}")
            print(f"  DS(v3) vs DS(v4):            cosine = {cosine_sim(ds_v3, ds_v4):.6f}")
            print()

        print("结论:")
        print("  cosine ≈ 1.0 → 同一模型，向量兼容，不用重新导入")
        print("  cosine < 0.9 → 不同模型，向量不兼容，需要重新导入")


if __name__ == "__main__":
    asyncio.run(main())
