import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

DEV = {"username": "devuser", "password": "correct-horse-battery"}
USER_PASSWORD = "another-long-password"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def backend_url():
    port = free_port()
    log = open(Path(__file__).resolve().parent / "backend.log", "w")
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "backend_server.py"), str(port)], stdout=log, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 40
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("backend exited early, see tests/backend.log")
        try:
            if httpx.get(url + "/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.3)
    else:
        proc.kill()
        raise RuntimeError("backend did not start")
    yield url
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    log.close()


class World:
    def __init__(self, url: str) -> None:
        self.url = url
        self.http = httpx.Client(base_url=url, timeout=15, headers={"User-Agent": "NexusConnectApp/test"})
        token = self.http.post("/api/auth/login", json=DEV).json()["accessToken"]
        self.dev = {"Authorization": f"Bearer {token}"}
        tag = uuid.uuid4().hex[:8]
        self.tag = tag
        r = self.http.put("/api/admin/command", json={"template": "TESTCMD {message}"}, headers=self.dev)
        assert r.status_code == 200, r.text
        self.username = f"caster{tag}"
<<<<<<< HEAD
        self.make_user(self.username, "user")
=======
        self.make_user(self.username, "broadcaster")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        self.web = self.web_headers(self.username)

    def make_user(self, name: str, role: str) -> dict:
        r = self.http.post("/__test/make-user", json={"username": name, "password": USER_PASSWORD, "role": role})
        assert r.status_code == 200, r.text
        return r.json()

    def web_headers(self, name: str) -> dict:
        r = self.http.post("/api/auth/login", json={"username": name, "password": USER_PASSWORD})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['accessToken']}"}

    def send(self, message: str = "hello players", headers: dict | None = None) -> dict:
        r = self.http.post("/api/broadcasts", json={"message": message}, headers=headers or self.web)
        assert r.status_code in (200, 201), r.text
        return r.json()

    def get(self, broadcast_id: str) -> dict:
        return self.http.get(f"/api/broadcasts/{broadcast_id}", headers=self.web).json()

    def cancel(self, broadcast_id: str):
        return self.http.post(f"/api/broadcasts/{broadcast_id}/cancel", headers=self.web)

    def wait_status(self, broadcast_id: str, wanted: set[str], timeout: float = 20) -> dict:
        end = time.time() + timeout
        last = {}
        while time.time() < end:
            last = self.get(broadcast_id)
            if last.get("status") in wanted:
                return last
            time.sleep(0.1)
        raise AssertionError(f"broadcast stuck at {last.get('status')}, wanted {wanted}")


@pytest.fixture()
def world(backend_url):
    w = World(backend_url)
    yield w
    w.http.close()
