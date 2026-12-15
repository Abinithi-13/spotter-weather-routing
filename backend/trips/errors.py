class ApiError(Exception):
    status = 400

    def __init__(self, code, message, status=None):
        super().__init__(message)
        self.code, self.message = code, message
        if status:
            self.status = status


class PlanningError(ApiError):
    status = 422


class ExternalAPIError(ApiError):
    status = 502
