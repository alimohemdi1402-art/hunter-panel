from providers.base import VPNProvider
from providers.mock import MockProvider
from providers.threexui import ThreeXUIProvider

PROVIDERS = {
    "mock": MockProvider,
    "threexui": ThreeXUIProvider,
}


def get_provider(panel):
    cls = PROVIDERS.get(panel.provider_type)
    if not cls:
        raise ValueError(f"Provider type نامعتبر: {panel.provider_type}")
    return cls(panel)


def register_provider(name: str, cls):
    PROVIDERS[name] = cls
