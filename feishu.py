import os
import httpx

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"

_token_cache = {"token": None, "expire": 0}


async def get_tenant_token() -> str:
    import time
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expire"]:
        return _token_cache["token"]

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal",
            json={
                "app_id": os.getenv("FEISHU_APP_ID"),
                "app_secret": os.getenv("FEISHU_APP_SECRET"),
            },
        )
    data = resp.json()
    token = data["tenant_access_token"]
    _token_cache["token"] = token
    _token_cache["expire"] = now + data.get("expire", 7200) - 60
    return token


async def send_text(open_id: str, text: str):
    import json
    token = await get_tenant_token()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{FEISHU_API_BASE}/im/v1/messages?receive_id_type=open_id",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "receive_id": open_id,
                "msg_type": "text",
                "content": json.dumps({"text": text}),
            },
        )
    print("[send_text]", resp.status_code, resp.json())


async def send_card(open_id: str, card: dict):
    import json
    token = await get_tenant_token()
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{FEISHU_API_BASE}/im/v1/messages?receive_id_type=open_id",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "receive_id": open_id,
                "msg_type": "interactive",
                "content": json.dumps(card),
            },
        )
    print("[send_card]", resp.status_code, resp.json())
