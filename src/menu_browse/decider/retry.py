"""Retry wrapper for a decider client. Retries transient failures only."""

import time
from collections.abc import Callable

from menu_browse.decider.client import DeciderClientError
from menu_browse.decider.contract import (
    DeciderClient,
    DecisionRequest,
    DecisionResponse,
)

RETRY_DELAYS_SECONDS = (1.0, 2.0)


class RetryingDecider:
    """Ask the inner client again after a retryable error, up to two retries."""

    def __init__(
        self,
        inner: DeciderClient,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._inner = inner
        self._sleep = sleep

    def ask(self, request: DecisionRequest) -> DecisionResponse:
        delays = iter(RETRY_DELAYS_SECONDS)
        while True:
            try:
                return self._inner.ask(request)
            except DeciderClientError as error:
                delay = next(delays, None) if error.retryable else None
                if delay is None:
                    raise
                self._sleep(delay)
