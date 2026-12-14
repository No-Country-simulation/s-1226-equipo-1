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
