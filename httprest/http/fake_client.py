"""Fake client."""

from typing import Any, Dict, List, Optional, Union

from httprest.http.base import HTTPResponse

from .base import HTTPClient
from .cert import ClientCertificate
from .errors import HTTPTimeoutError
from .timeout import Timeout as _Timeout


class FakeHTTPClient(HTTPClient):
    """Fake HTTP client."""

    def __init__(
        self, responses: Optional[List[Union[Exception, HTTPResponse]]] = None
    ) -> None:
        super().__init__()
        self.history: List[Dict[str, Optional[Any]]] = []
        self._responses = responses

    def _request(
        self,
        method: str,
        url: str,
        data: Optional[Union[dict, bytes]] = None,
        json: Optional[dict] = None,
        headers: Optional[dict] = None,
        cert: Optional[ClientCertificate] = None,
        timeout: Optional[_Timeout] = None,
    ) -> HTTPResponse:
        # pylint:disable=too-many-arguments
        entry: dict = {
            "_method": "_request",
            "method": method,
            "url": url,
        }

        if data is not None:
            entry["data"] = data
        if json is not None:
            entry["json"] = json
        if headers is not None:
            entry["headers"] = headers
        if cert is not None:
            entry["cert"] = cert
        if timeout is not None:
            entry["timeout"] = timeout

        self.history.append(entry)
        if not self._responses:
            raise HTTPTimeoutError("No response provided")

        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response

        return response
