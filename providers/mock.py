import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from providers.base import VPNProvider


class MockProvider(VPNProvider):
    """Provider ساختگی برای تست — بدون اتصال به پنل VPN واقعی"""

    _store = {}  # email -> dict

    def test_connection(self) -> bool:
        return True

    def create_client(self, email: str, traffic_gb: int, days: int) -> dict:
        if email in self._store:
            return {"ok": False, "message": "این مشتری از قبل وجود دارد."}

        expires = datetime.now(timezone.utc) + timedelta(days=days)
        config_link = f"mock://{email}?token={secrets.token_urlsafe(16)}"

        self._store[email] = {
            "email": email,
            "traffic_gb": traffic_gb,
            "days": days,
            "expires_at": expires.isoformat(),
            "config_link": config_link,
            "status": "active",
        }
        return {"ok": True, "config_link": config_link, "message": "مشتری ساخته شد (mock)."}

    def get_client(self, email: str) -> Optional[dict]:
        return self._store.get(email)

    def renew_client(self, email: str, traffic_gb: int, days: int) -> dict:
        client = self._store.get(email)
        if not client:
            return {"ok": False, "message": "مشتری پیدا نشد."}

        client["traffic_gb"] = traffic_gb
        client["days"] = days
        client["expires_at"] = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        client["status"] = "active"
        return {"ok": True, "message": "تمدید شد (mock)."}

    def delete_client(self, email: str) -> dict:
        if email in self._store:
            del self._store[email]
            return {"ok": True, "message": "حذف شد (mock)."}
        return {"ok": False, "message": "مشتری پیدا نشد."}

    def get_config_link(self, email: str) -> Optional[str]:
        client = self._store.get(email)
        return client["config_link"] if client else None
