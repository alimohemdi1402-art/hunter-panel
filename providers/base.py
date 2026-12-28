from abc import ABC, abstractmethod
from typing import Optional


class VPNProvider(ABC):
    """Interface مشترک برای همه پنل‌های VPN"""

    def __init__(self, panel):
        self.panel = panel

    @abstractmethod
    def test_connection(self) -> bool:
        """تست اتصال به پنل VPN"""
        pass

    @abstractmethod
    def create_client(self, email: str, traffic_gb: int, days: int) -> dict:
        """ساخت مشتری جدید. خروجی: {'ok': bool, 'config_link': str, 'message': str}"""
        pass

    @abstractmethod
    def get_client(self, email: str) -> Optional[dict]:
        """دریافت اطلاعات مشتری. خروجی: dict یا None"""
        pass

    @abstractmethod
    def renew_client(self, email: str, traffic_gb: int, days: int) -> dict:
        """تمدید مشتری. خروجی: {'ok': bool, 'message': str}"""
        pass

    @abstractmethod
    def delete_client(self, email: str) -> dict:
        """حذف مشتری. خروجی: {'ok': bool, 'message': str}"""
        pass

    @abstractmethod
    def get_config_link(self, email: str) -> Optional[str]:
        """دریافت لینک کانفیگ مشتری"""
        pass
