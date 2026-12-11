class ResourceNotFoundException(Exception):
    """Raised when a requested resource does not exist or is not accessible."""

    def __init__(self, message: str = "Resource you are looking for not found!") -> None:
        self.message = message
        super().__init__(self.message)


class DocumentProcessingException(Exception):
    """Raised when document parsing, chunking, or embedding fails."""

    def __init__(self, message: str = "Error in processing document") -> None:
        self.message = message
        super().__init__(self.message)


class AuthenticationException(Exception):
    """Raised when authentication credentials or JWT tokens are invalid."""

    def __init__(self, message: str = "Unauthorized") -> None:
        self.message = message
        super().__init__(self.message)


class AuthorizationException(Exception):
    """Raised when an authenticated user lacks required permissions."""

    def __init__(self, message: str = "Forbidden: insufficient permissions") -> None:
        self.message = message
        super().__init__(self.message)


class BadRequestException(Exception):
    """Raised when client input fails business validation."""

    def __init__(self, message: str = "Invalid request") -> None:
        self.message = message
        super().__init__(self.message)

