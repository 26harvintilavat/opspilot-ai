class OpsPilotError(Exception):
    """Base exception for expected OpsPilot application errors."""


class ConfigurationError(OpsPilotError):
    """Raised when application configuration is invalid."""


class IntegrationError(OpsPilotError):
    """Raised when communication with an external service fails."""
