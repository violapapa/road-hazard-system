"""Framework-neutral errors raised by application use cases."""


class ApplicationError(Exception):
    """Base class for expected application failures."""


class AuthenticationError(ApplicationError):
    """Credentials or tokens are invalid."""


class InactiveAccountError(ApplicationError):
    """The account exists but is not permitted to authenticate."""


class ConflictError(ApplicationError):
    """The requested state conflicts with existing data."""


class NotFoundError(ApplicationError):
    """A requested resource does not exist."""


class InvalidOperationError(ApplicationError):
    """The requested state transition is not allowed."""


class TaskQueueUnavailableError(ApplicationError):
    """The asynchronous broker or result backend cannot be reached."""


class FileValidationError(ApplicationError):
    """An uploaded file violates the accepted format or size policy."""
