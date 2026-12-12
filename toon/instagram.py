"""Instagram API (Instagram 로그인 방식)로 캐러셀 게시 + 토큰 갱신.

흐름: 이미지마다 컨테이너 생성 → 캐러셀 컨테이너 생성 → 처리 완료 대기 → 게시
이미지는 Instagram 서버가 가져갈 수 있는 공개 URL이어야 한다 (JPEG).
"""

from __future__ import annotations

import os
import time

import requests

BASE = "https://graph.instagram.com"


class InstagramError(RuntimeError):
    pass


def _json(r: requests.Response) -> dict:
    try:
        body = r.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


class Instagram:
    def __init__(self, api_version: str, token: str | None = None, user_id: str | None = None):
        self.base = f"{BASE}/{api_version}"
        self.token = token or os.environ.get("IG_ACCESS_TOKEN", "")
        if not self.token:
            raise InstagramError("IG_ACCESS_TOKEN 환경변수가 없어요.")
        self._user_id = user_id or os.environ.get("IG_USER_ID") or None

    # 에러 메시지에 토큰이 들어간 URL이 찍히지 않도록 직접 처리
    def _call(self, method: str, path: str, **params) -> dict:
        params["access_token"] = self.token
        url = f"{self.base}/{path}"
        kwargs = {"params": params} if method == "GET" else {"data": params}
        try:
            r = requests.request(method, url, timeout=60, **kwargs)
        except requests.RequestException as e:
            raise InstagramError(f"{method} /{path} 네트워크 오류: {type(e).__name__}") from None
        body = _json(r)
        if r.status_code >= 400 or "error" in body:
            err = body.get("error", {})
            raise InstagramError(
                f"{method} /{path} 실패 ({r.status_code}): {err.get('message', r.text[:200])} "
                f"[code={err.get('code')}, subcode={err.get('error_subcode')}]"
            )
        return body

    def me(self) -> dict:
        return self._call("GET", "me", fields="user_id,username,account_type")

    @property
    def user_id(self) -> str:
        if not self._user_id:
            self._user_id = str(self.me()["user_id"])
        return self._user_id

    def _wait_ready(self, container_id: str, timeout: int = 180):
        deadline = time.time() + timeout
        while time.time() < deadline:
            status = self._call("GET", container_id, fields="status_code").get("status_code")
            if status == "FINISHED":
                return
            if status in ("ERROR", "EXPIRED"):
                raise InstagramError(f"컨테이너 {container_id} 처리 실패: {status}")
            time.sleep(4)
        raise InstagramError(f"컨테이너 {container_id} 처리 시간 초과")

    def publish_carousel(self, image_urls: list[str], caption: str) -> dict:
        if not 2 <= len(image_urls) <= 10:
            raise InstagramError(f"캐러셀은 2~10장이어야 해요 (지금 {len(image_urls)}장).")
        children = []
        for url in image_urls:
            child = self._call("POST", f"{self.user_id}/media", image_url=url, is_carousel_item="true")
            children.append(child["id"])
            print(f"  · 컨테이너 {child['id']} ← {url.rsplit('/', 1)[-1]}")
        for cid in children:
            self._wait_ready(cid)
        carousel = self._call(
            "POST", f"{self.user_id}/media",
            media_type="CAROUSEL", children=",".join(children), caption=caption,
        )
        self._wait_ready(carousel["id"])
        published = self._call("POST", f"{self.user_id}/media_publish", creation_id=carousel["id"])
        media_id = published["id"]
        info = self._call("GET", media_id, fields="permalink")
        return {"media_id": media_id, "permalink": info.get("permalink", "")}

    def refresh_token(self) -> tuple[str, int]:
        """장기 토큰(60일) 연장. 발급 후 24시간이 지나야 가능. (새 토큰, 남은 초)"""
        r = requests.get(
            f"{BASE}/refresh_access_token",
            params={"grant_type": "ig_refresh_token", "access_token": self.token},
            timeout=30,
        )
        body = _json(r)
        if r.status_code >= 400 or "access_token" not in body:
            msg = body.get("error", {}).get("message", r.text[:200])
            raise InstagramError(f"토큰 갱신 실패 ({r.status_code}): {msg}")
        return body["access_token"], int(body.get("expires_in", 0))


def wait_until_public(urls: list[str], timeout: int = 180):
    """push 직후엔 raw URL이 잠깐 404일 수 있어서 모두 열릴 때까지 대기."""
    deadline = time.time() + timeout
    pending = list(urls)
    while pending and time.time() < deadline:
        pending = [u for u in pending if requests.head(u, timeout=20, allow_redirects=True).status_code != 200]
        if pending:
            time.sleep(5)
    if pending:
        raise InstagramError(f"공개 URL에 접근할 수 없어요 (저장소가 public 인지 확인): {pending[0]}")
