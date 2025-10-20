"""Custom exceptions for InboxGenie backend."""

class InboxGenieError(Exception):
    """Base exception for InboxGenie application."""
    pass

class LLMProviderError(InboxGenieError):
    """Exception raised when LLM provider fails."""
    pass

class ConfigurationError(InboxGenieError):
    """Exception raised for configuration issues."""
    pass

class ValidationError(InboxGenieError):
    """Exception raised for validation failures."""
    pass

class ServiceUnavailableError(InboxGenieError):
    """Exception raised when a required service is unavailable."""
    pass
