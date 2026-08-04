"""Decorator demo — agent message pipeline (GoF Decorator, not @syntax)."""

__version__ = "0.1.0"

from .demo import (
    AuthHandler,
    CoreHandler,
    LoggingHandler,
    MessageHandler,
    ThrottleHandler,
    main,
)

__all__ = [
    "AuthHandler",
    "CoreHandler",
    "LoggingHandler",
    "MessageHandler",
    "ThrottleHandler",
    "main",
]
