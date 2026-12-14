from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import httpx

from nexus_agent.models import Job, parse_time


class ApiError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"{status}: {detail}")
        self.status = status
        self.detail = detail


class NetworkError(Exception):
    pass


@dataclass
class LoginResult:
    username: str
    role: str
    countdown_seconds: int


class ApiClient:
    def __init__(self, base_url: str, agent_id: str, hostname: str, version: str, timeout: float = 10.0) -> None:
        self.base_url = base_url
        self.agent_id = agent_id
        self.hostname = hostname[:64] or "windows-pc"
        self.version = version
        self.token: str | None = None
        self.device_key: str | None = None
        self.expires_at: datetime | None = None
        self.issued_at: datetime | None = None
        self._offset = timedelta(0)
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            follow_redirects=False,
            headers={"User-Agent": f"NexusConnectAgent/{version}"},
        )

    def server_now(self) -> datetime:
        return datetime.now(timezone.utc) + self._offset

    def _note_time(self, data: dict) -> None:
        server_time = parse_time(data.get("serverTime"))
        if server_time is not None:
            self._offset = server_time - datetime.now(timezone.utc)

    def _store_token(self, data: dict) -> None:
        self.token = data["accessToken"]
        self.expires_at = parse_time(data.get("expiresAt"))
        self.issued_at = self.server_now()

    async def _request(self, method: str, path: str, body: dict | None = None, auth: bool = True) -> dict:
        headers = {}
        if auth:
            if not self.token:
                raise ApiError(401, "Not signed in")
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            response = await self._http.request(method, path, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise NetworkError(type(exc).__name__) from exc
        if response.status_code == 204:
            return {}
        try:
            data = response.json()
        except ValueError:
            data = {}
        if response.status_code >= 300:
            detail = data.get("detail") if isinstance(data, dict) else None
            if isinstance(detail, list):
                detail = "; ".join(str(d.get("msg", d)) if isinstance(d, dict) else str(d) for d in detail)
            raise ApiError(response.status_code, str(detail or response.reason_phrase or "Request failed"))
        if not isinstance(data, dict):
            raise ApiError(502, "Unexpected response from the server")
        self._note_time(data)
        return data

    def _keep_key(self, data: dict) -> None:
        key = data.get("deviceKey")
        self.device_key = key if isinstance(key, str) and key else None

    async def login(self, username: str, password: str, remember: bool = False) -> LoginResult:
        data = await self._request(
            "POST",
            "/api/agent/login",
            {
                "username": username,
                "password": password,
                "remember": remember,
                "agentId": self.agent_id,
                "hostname": self.hostname,
                "version": self.version,
            },
            auth=False,
        )
        self._store_token(data)
        self._keep_key(data)
        user = data.get("user") or {}
        return LoginResult(user.get("username", username), user.get("role", ""), int(data.get("countdownSeconds", 10)))

    async def pair(self, code: str, remember: bool = False) -> LoginResult:
        data = await self._request(
            "POST",
            "/api/agent/pair/redeem",
            {"code": code, "remember": remember, "agentId": self.agent_id, "hostname": self.hostname, "version": self.version},
            auth=False,
        )
        self._store_token(data)
        self._keep_key(data)
        user = data.get("user") or {}
        return LoginResult(user.get("username", ""), user.get("role", ""), int(data.get("countdownSeconds", 10)))

<<<<<<< HEAD
=======
    async def local(self) -> LoginResult:
        data = await self._request(
            "POST",
            "/api/agent/local",
            {"agentId": self.agent_id, "hostname": self.hostname, "version": self.version},
            auth=False,
        )
        self._store_token(data)
        user = data.get("user") or {}
        return LoginResult(user.get("username", ""), user.get("role", ""), int(data.get("countdownSeconds", 10)))

>>>>>>> 1754911 (Nexus Connect v0.1.4)
    async def resume(self, key: str) -> LoginResult:
        data = await self._request(
            "POST",
            "/api/agent/resume",
            {"deviceKey": key, "agentId": self.agent_id, "hostname": self.hostname, "version": self.version},
            auth=False,
        )
        self._store_token(data)
        user = data.get("user") or {}
        return LoginResult(user.get("username", ""), user.get("role", ""), int(data.get("countdownSeconds", 10)))

    async def refresh(self) -> None:
        self._store_token(await self._request("POST", "/api/agent/refresh", {}))

    async def logout(self, forget: bool = False) -> None:
        await self._request("POST", "/api/agent/logout?forget=true" if forget else "/api/agent/logout", {})
        self.token = None

    async def list_jobs(self) -> list[Job]:
        data = await self._request("GET", "/api/agent/jobs")
        jobs = []
        for item in data.get("jobs", []):
            try:
                jobs.append(Job.from_api(item))
            except ValueError:
                continue
        return jobs

    async def _job_call(self, job_id: str, action: str, body: dict | None = None) -> Job:
        data = await self._request("POST", f"/api/agent/jobs/{job_id}/{action}", body or {})
        return Job.from_api(data["job"])

    async def claim(self, job_id: str) -> Job:
        return await self._job_call(job_id, "claim")

    async def countdown(self, job_id: str) -> Job:
        return await self._job_call(job_id, "countdown")

    async def prepare(self, job_id: str) -> Job:
        return await self._job_call(job_id, "prepare")

    async def prepared(self, job_id: str, report: dict) -> Job:
        return await self._job_call(job_id, "prepared", report)

    async def confirm(self, job_id: str) -> Job:
        return await self._job_call(job_id, "confirm")

    async def cancel(self, job_id: str, reason: str) -> Job:
        return await self._job_call(job_id, "cancel", {"reason": reason})

    async def fail(self, job_id: str, code: str, detail: str) -> Job:
        return await self._job_call(job_id, "fail", {"code": code, "detail": detail[:300]})

    async def aclose(self) -> None:
        await self._http.aclose()
