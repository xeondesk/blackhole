"""Service exceptions mapped to HTTP responses by the API."""


class ServiceError(Exception):
    status_code = 400


class OptionValidationError(ServiceError):
    status_code = 422


class OutputTooLargeError(ServiceError):
    status_code = 413


class ServiceBusyError(ServiceError):
    status_code = 503
