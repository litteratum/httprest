"""Timeout wrappers."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Timeout:
    """HTTP request timeout.

    `None` means "no timeout".

    :param connect: connect timeout in seconds
    :param read: read timeout in seconds
    """

    connect: Optional[float] = None
    read: Optional[float] = None
