"""
Base class for services: a unit of business logic that returns a Result
instead of raising.

    class ArchiveRepositoryService(Service):
        required = ("repository", "user")
        optional = {"reason": ""}

        def execute(self):
            if not self.repository.is_admin(self.user):
                raise ServiceError("You can't archive this repository.", code="forbidden")
            self.repository.archived = True
            self.repository.save()
            return self.repository

    result = ArchiveRepositoryService.call(repository=repo, user=request.user)
    if result.success:
        repo = result.value
    else:
        messages.error(request, result.error.message)

Failures:
    - Expected ones: raise ServiceError. The message is meant for the user.
    - Django ValidationError: turned into an error with code "invalid" and
      the per-field messages in error.details.
    - Anything else is a bug: logged with its traceback, and returned as an
      error with code "unexpected" and a generic message. The exception is
      kept on error.exception for debugging.

Arguments: list the keyword arguments in required, and those with a default
in optional; each becomes an attribute (self.repository, self.reason). A
missing or unknown keyword is a bug in the caller, not a failed Result: it
raises TypeError straight away.

Transactions: execute() runs inside transaction.atomic() unless the service
sets atomic = False, so a failure rolls back everything it wrote.
"""

import logging
from copy import copy
from dataclasses import dataclass
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """An expected failure, with a message that can be shown to the user."""

    def __init__(self, message, *, code="error", details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        # Extra context, e.g. {"name": ["This name is taken."]} for a form.
        self.details = details or {}
        # The original exception, for unexpected errors.
        self.exception = None

    def __repr__(self):
        return f"ServiceError(code={self.code!r}, message={self.message!r})"


@dataclass(frozen=True)
class Result:
    success: bool
    value: Any = None
    error: ServiceError | None = None

    @classmethod
    def ok(cls, value=None):
        return cls(success=True, value=value)

    @classmethod
    def failure(cls, error):
        return cls(success=False, error=error)

    @property
    def failed(self):
        return not self.success

    def __bool__(self):
        return self.success

    def unwrap(self):
        """The value, or raise the error. Handy in tests and scripts."""
        if self.failed:
            raise self.error
        return self.value


class Service:
    # Keyword arguments call() must be given.
    required: tuple[str, ...] = ()
    # Keyword arguments call() may be given, with their defaults.
    optional: dict[str, Any] = {}
    # Run execute() in a transaction, rolled back on any failure.
    atomic = True

    def __init__(self, **kwargs):
        name = type(self).__name__
        missing = [key for key in self.required if key not in kwargs]
        if missing:
            raise TypeError(
                f"{name} is missing required arguments: {', '.join(missing)}"
            )
        unknown = [
            key
            for key in kwargs
            if key not in self.required and key not in self.optional
        ]
        if unknown:
            raise TypeError(f"{name} got unknown arguments: {', '.join(unknown)}")
        for key, default in self.optional.items():
            # copy() so a mutable default ([] or {}) isn't shared between calls.
            setattr(self, key, kwargs[key] if key in kwargs else copy(default))
        for key in self.required:
            setattr(self, key, kwargs[key])

    @classmethod
    def call(cls, **kwargs) -> Result:
        # Built outside the try: bad arguments are a bug in the caller.
        return cls(**kwargs).run()

    def run(self) -> Result:
        try:
            if self.atomic:
                with transaction.atomic():
                    value = self.execute()
            else:
                value = self.execute()
        except ServiceError as error:
            return Result.failure(error)
        except ValidationError as exc:
            return Result.failure(self._from_validation_error(exc))
        except Exception as exc:
            logger.exception("%s failed unexpectedly", type(self).__name__)
            error = ServiceError(
                "Something went wrong. Please try again.", code="unexpected"
            )
            error.exception = exc
            return Result.failure(error)
        return Result.ok(value)

    def execute(self):
        """Do the work and return the value for result.value."""
        raise NotImplementedError(f"{type(self).__name__} must define execute()")

    @staticmethod
    def _from_validation_error(exc):
        if hasattr(exc, "error_dict"):
            details = exc.message_dict
            message = next(iter(details.values()))[0]
        else:
            details = {}
            message = exc.messages[0]
        return ServiceError(message, code="invalid", details=details)
