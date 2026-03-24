import httpx
from leon import config


def _client(admin: bool = False) -> httpx.Client:
    headers = {}
    if admin:
        headers["X-Admin-Key"] = config.ADMIN_API_KEY
    return httpx.Client(base_url=config.API_URL, headers=headers, timeout=60)


def get_protocols() -> list[dict]:
    with _client() as c:
        return c.get("/api/v1/protocols").raise_for_status().json()


def get_events(protocol: str = "", urgency: int = 0) -> list[dict]:
    params: dict = {}
    if protocol:
        params["protocol"] = protocol
    if urgency:
        params["urgency"] = urgency
    with _client() as c:
        return c.get("/api/v1/events", params=params).raise_for_status().json()


def get_content(content_type: str, published_only: bool = False) -> list[dict]:
    """content_type: updates | docs | devhang"""
    params = {"published": "true"} if published_only else {}
    with _client() as c:
        return c.get(f"/api/v1/content/{content_type}", params=params).raise_for_status().json()


def daas_chat(protocol_name: str, question: str) -> dict:
    with _client() as c:
        return c.post(
            "/api/v1/daas/chat",
            json={"protocol_name": protocol_name, "question": question},
        ).raise_for_status().json()


def daas_protocols() -> list[dict]:
    with _client() as c:
        return c.get("/api/v1/daas/protocols").raise_for_status().json()


def run_pipeline() -> dict:
    with _client(admin=True) as c:
        return c.post("/api/v1/admin/scan/run").raise_for_status().json()


def publish_record(table: str, record_id: str) -> dict:
    with _client(admin=True) as c:
        return c.patch(f"/api/v1/admin/publish/{table}/{record_id}").raise_for_status().json()


def create_content(content_type: str, data: dict) -> dict:
    """content_type: updates | docs | devhang"""
    with _client(admin=True) as c:
        return c.post(f"/api/v1/admin/content/{content_type}", json=data).raise_for_status().json()
