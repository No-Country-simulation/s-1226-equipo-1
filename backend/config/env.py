"""Read configuration from environment variables.

Shared by every settings module, so development, testing and production
settings read variables the same way.
"""

import os

from django.core.exceptions import ImproperlyConfigured


def get_env_var(
    name: str,
    *,
    default: str | None = None,
    required: bool = False,
) -> str | None:
    """Return the value of the environment variable ``name``.

    An empty value counts as not set. When the variable is not set, raise
    ``ImproperlyConfigured`` if ``required`` is true; otherwise return
    ``default``. ``default`` is ignored when ``required`` is true.
    """
    value = os.environ.get(name)
    if value:
        return value
    if required:
        raise ImproperlyConfigured(
            f"Missing environment variable {name}. "
            "Copy backend/.env.example to backend/.env and fill it in."
        )
    return default


def get_env_bool(name: str, *, default: bool = False) -> bool:
    """Read a boolean environment value and reject ambiguous spellings."""
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ImproperlyConfigured(
        f"Environment variable {name} must be true/false, 1/0, yes/no or on/off."
    )


def get_env_list(
    name: str,
    *,
    default: tuple[str, ...] = (),
    required: bool = False,
) -> list[str]:
    """Read a comma-separated environment variable as a trimmed list."""
    value = os.environ.get(name)
    if value is None or not value.strip():
        if required:
            raise ImproperlyConfigured(f"Missing environment variable {name}.")
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]
