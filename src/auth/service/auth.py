import json
import logging

import aiohttp
from auth.exc import TikTokAuthException
from config import DATA_DIR, TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET
from lib.util import get_datetime


class AuthService:
    def __init__(self):
        self._logger = logging.getLogger(self.__class__.__name__)
        self._access_token_path = DATA_DIR / "tiktok_access_token.json"

    async def get_access_token(self):
        if self._access_token_path.exists():
            with open(self._access_token_path, "r") as f:
                data = json.load(f)

            if data["created_at"] + data["expires_in"] > get_datetime().timestamp():
                return data["access_token"]

        data = await self._fetch_access_token()
        await self._persist_access_token(data)
        return data["access_token"]

    async def refresh_access_token(self) -> str:
        data = await self._fetch_access_token()
        data["created_at"] = get_datetime().timestamp()
        await self._persist_access_token(data)
        return data["access_token"]

    async def _fetch_access_token(self) -> dict:
        url = "https://open.tiktokapis.com/v2/oauth/token/"
        async with aiohttp.ClientSession() as sess:
            rsp = await sess.post(
                url,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={
                    "client_key": TIKTOK_CLIENT_KEY,
                    "client_secret": TIKTOK_CLIENT_SECRET,
                    "grant_type": "client_credentials",
                },
            )

            data = await rsp.json()

            if not rsp.ok:
                self._logger.error(f"Failed to get access token: {rsp.status}\n{data}")
                raise TikTokAuthException(f"Failed to get access token: {rsp.status}")

            return data

    async def _persist_access_token(self, payload: dict) -> None:
        payload["created_at"] = get_datetime().timestamp()
        with open(self._access_token_path, "w") as f:
            json.dump(payload, f)
