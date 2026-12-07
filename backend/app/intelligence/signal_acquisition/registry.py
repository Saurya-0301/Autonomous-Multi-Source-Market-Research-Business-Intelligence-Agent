"""Extensible registry for managing pluggable SourceAdapters."""

from app.core.logging import get_logger
from app.intelligence.signal_acquisition.adapters import (
    CompanyWebsiteAdapter,
    MockSourceAdapter,
    PublicReportAdapter,
    SourceAdapter,
    TavilySourceAdapter,
    WebPageSourceAdapter,
)

logger = get_logger(__name__)


class SourceAdapterRegistry:
    """Registry allowing new source adapters to be plugged in dynamically."""

    def __init__(self) -> None:
        self._adapters: dict[str, SourceAdapter] = {}

    def register(self, adapter: SourceAdapter) -> None:
        self._adapters[adapter.name] = adapter

    def get(self, name: str) -> SourceAdapter | None:
        return self._adapters.get(name)

    def search_adapters(self) -> list[SourceAdapter]:
        """Return adapters capable of keyword search."""
        return [
            adapter
            for name, adapter in self._adapters.items()
            if name in {"tavily_search", "mock_source"} or hasattr(adapter, "supports_search")
        ]

    def list_names(self) -> list[str]:
        return list(self._adapters.keys())


def build_default_registry(*, tavily_api_key: str | None, mock_mode: bool) -> SourceAdapterRegistry:
    """Build the default Phase 3 adapter registry based on runtime configuration."""
    registry = SourceAdapterRegistry()
    web_adapter = WebPageSourceAdapter()
    registry.register(web_adapter)
    registry.register(CompanyWebsiteAdapter())
    registry.register(PublicReportAdapter())

    if tavily_api_key and not mock_mode:
        registry.register(TavilySourceAdapter(api_key=tavily_api_key, web_adapter=web_adapter))
        logger.info("Registered live TavilySourceAdapter")
    else:
        registry.register(MockSourceAdapter())
        logger.info("Registered MockSourceAdapter (mock_mode=%s, tavily_key=%s)", mock_mode, bool(tavily_api_key))

    return registry

