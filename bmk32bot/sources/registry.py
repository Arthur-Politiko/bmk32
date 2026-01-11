"""
Source adapter registry.

Maps source names to adapter classes.
"""
from sources.wekan_adapter import WekanAdapter


SOURCE_ADAPTERS = {
    "wekan": WekanAdapter,
}


def get_adapter(source_name: str):
    """Return adapter class for the source name."""
    return SOURCE_ADAPTERS.get(source_name)
