import requests
from datetime import datetime, timedelta, timezone
from typing import Optional
from providers.base import VPNProvider


class ThreeXUIProvider(VPNProvider):
    """Provider برای پنل 3x-ui"""

    def __init__(self, panel):
        super().__init__(panel)
        self.base_url = (panel.url or "").rstrip("/")
        self.api_token = panel.api_token or ""
        self.session = requests.Session()
        if self.api_token:
            self.session.headers.update({
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json",
            })

    def _request(self, method: str, path: str, **kwargs):
        url = f"{self.base_url}{path}"
        resp = self.session.request(method, url, timeout=20, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def test_connection(self) -> bool:
        try:
            data = self._request("GET", "/panel/api/inbounds/list")
            return data.get("success", False)
        except Exception:
            return False

    def create_client(self, email: str, traffic_gb: int, days: int, inbound_id: Optional[int] = None) -> dict:
        try:
            if not inbound_id:
                return {"ok": False, "message": "Inbound ID تنظیم نشده."}

            total_bytes = int(traffic_gb) * 1024 * 1024 * 1024
            expiry_ms = int((datetime.now(timezone.utc) + timedelta(days=days)).timestamp() * 1000)

            payload = {
                "id": inbound_id,
                "settings": f'{{"clients":[{{"email":"{email}","enable":true,"totalGB":{total_bytes},"expiryTime":{expiry_ms},"limitIp":0,"tgId":0,"subId":""}}]}}',
            }
            data = self._request("POST", "/panel/api/inbounds/addClient", json=payload)
            if not data.get("success"):
                return {"ok": False, "message": data.get("msg", "خطا در ساخت مشتری.")}

            config_link = f"{self.base_url}/sub/{email}"
            return {"ok": True, "config_link": config_link, "message": "مشتری ساخته شد."}
        except Exception as e:
            return {"ok": False, "message": f"خطا: {e}"}

    def get_client(self, email: str) -> Optional[dict]:
        try:
            data = self._request("GET", f"/panel/api/inbounds/getClientTraffics/{email}")
            if not data.get("success"):
                return None
            obj = data.get("obj", {})
            return {
                "email": email,
                "traffic_gb": round(obj.get("total", 0) / (1024**3), 2),
                "status": "active" if obj.get("enable") else "disabled",
            }
        except Exception:
            return None

    def renew_client(self, email: str, traffic_gb: int, days: int) -> dict:
        try:
            total_bytes = int(traffic_gb) * 1024 * 1024 * 1024
            expiry_ms = int((datetime.now(timezone.utc) + timedelta(days=days)).timestamp() * 1000)
            payload = {
                "email": email,
                "totalGB": total_bytes,
                "expiryTime": expiry_ms,
            }
            data = self._request("POST", f"/panel/api/inbounds/updateClient/{email}", json=payload)
            if not data.get("success"):
                return {"ok": False, "message": data.get("msg", "خطا در تمدید.")}
            return {"ok": True, "message": "تمدید شد."}
        except Exception as e:
            return {"ok": False, "message": f"خطا: {e}"}

    def delete_client(self, email: str) -> dict:
        try:
            data = self._request("POST", f"/panel/api/inbounds/{0}/delClient/{email}")
            if not data.get("success"):
                return {"ok": False, "message": data.get("msg", "خطا در حذف.")}
            return {"ok": True, "message": "حذف شد."}
        except Exception as e:
            return {"ok": False, "message": f"خطا: {e}"}

    def get_config_link(self, email: str) -> Optional[str]:
        return f"{self.base_url}/sub/{email}"
