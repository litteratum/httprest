"""Tests for the `urllib` HTTP client."""

import json as jsonlib
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional
from unittest.mock import MagicMock, patch

import pytest

from httprest.http.auth import BasicAuth
from httprest.http.errors import (
    HTTPConnectTimeoutError,
    HTTPReadTimeoutError,
    HTTPRequestError,
    HTTPTimeoutError,
)
from httprest.http.timeout import Timeout
from httprest.http.urllib_client import UrllibHTTPClient


@dataclass
class ClientComponents:
    """Client components.

    Consists of the client itself + patched `urllib.request`.
    """

    client: UrllibHTTPClient
    urllib_request: MagicMock


class UrllibResponse:
    """`urllib.request` response."""

    def __init__(
        self,
        status: int = 200,
        data: bytes = b"",
        json: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> None:
        self.status = status
        self.data = data
        self.headers = headers or {}

        if json:
            self.headers["Content-Type"] = "application/json"
            self.data = jsonlib.dumps(json).encode()

    def read(self) -> bytes:
        """Read the response body."""
        return self.data


@contextmanager
def patched_client(
    timeout: Optional[Timeout] = None,
    response: Optional[UrllibResponse] = None,
) -> Iterator[ClientComponents]:
    """Return patched client."""
    with patch(
        "httprest.http.urllib_client.urllib.request", new=MagicMock()
    ) as mock:
        mock.urlopen.return_value.__enter__.return_value = (
            response or UrllibResponse()
        )
        yield ClientComponents(
            client=UrllibHTTPClient(timeout), urllib_request=mock
        )


def test_json_request():
    """Test for the JSON request."""
    with patched_client(
        Timeout(read=2), response=UrllibResponse(json={"k": "v"})
    ) as comps:
        comps.urllib_request.Request.return_value = "mocked"

        resp = comps.client.request(
            "get",
            "http://example.com",
            json={"k": "v"},
            headers={"X-Test": "test"},
            params={"p": "example value"},
            auth=BasicAuth("user", "__secret__"),
        )
        assert resp.status_code == 200
        assert resp.json == {"k": "v"}

    comps.urllib_request.Request.assert_called_once_with(
        "http://example.com?p=example+value",
        data=b'{"k": "v"}',
        headers={
            "X-Test": "test",
            "Content-Type": "application/json",
            "Authorization": "Basic dXNlcjpfX3NlY3JldF9f",
        },
        method="GET",
    )
    comps.urllib_request.urlopen.assert_called_once_with("mocked", timeout=2)


@pytest.mark.parametrize(
    ["default", "per_request", "expected"],
    [
        pytest.param(None, None, None, id="no timeout"),
        pytest.param(Timeout(read=2), None, 2, id="default"),
        pytest.param(None, Timeout(read=4), 4, id="per-request only"),
        pytest.param(
            Timeout(read=2), Timeout(read=4), 4, id="per-request wins"
        ),
        pytest.param(Timeout(read=2), Timeout(), None, id="timeout disabled"),
    ],
)
def test_timeout(
    default: Optional[Timeout],
    per_request: Optional[Timeout],
    expected: Optional[float],
):
    """Test which timeout is used for the request.

    The per-request timeout must replace the default one as a whole.
    """
    with patched_client(default) as comps:
        comps.urllib_request.Request.return_value = "mocked"

        resp = comps.client.request(
            "get", "http://example.com", timeout=per_request
        )
        assert resp.status_code == 200

    comps.urllib_request.urlopen.assert_called_once_with(
        "mocked", timeout=expected
    )


def test_connect_timeout():
    """Test timeout while connecting.

    `urllib` is not patched, only the socket is: the test also checks the
    way `urllib` reports the timeout.
    """
    with (
        patch(
            "socket.create_connection", side_effect=TimeoutError("timed out")
        ),
        pytest.raises(HTTPConnectTimeoutError),
    ):
        UrllibHTTPClient().request("get", "http://example.com")


def test_read_timeout():
    """Test timeout while waiting for the response.

    `urllib` is not patched, only the connection is: the test also checks
    the way `urllib` reports the timeout.
    """
    with (
        patch("socket.create_connection"),
        patch(
            "http.client.HTTPConnection.getresponse",
            side_effect=TimeoutError("timed out"),
        ),
        pytest.raises(HTTPReadTimeoutError),
    ):
        UrllibHTTPClient().request("get", "http://example.com")


def test_read_timeout_response_body():
    """Test timeout while reading the response body."""
    response = MagicMock()
    response.read.side_effect = TimeoutError("timed out")

    with (
        patched_client(response=response) as comps,
        pytest.raises(HTTPReadTimeoutError),
    ):
        comps.client.request("get", "http://example.com")


def test_connection_error_is_not_timeout():
    """Test that a failure to connect is not reported as a timeout."""
    with (
        patch(
            "socket.create_connection",
            side_effect=ConnectionRefusedError(111, "Connection refused"),
        ),
        pytest.raises(HTTPRequestError) as exc_info,
    ):
        UrllibHTTPClient().request("get", "http://example.com")
    assert not issubclass(exc_info.type, HTTPTimeoutError)


def test_empty_json_object():
    """Test for an empty JSON request."""
    with patched_client(
        Timeout(read=2), response=UrllibResponse(json={"k": "v"})
    ) as comps:
        comps.urllib_request.Request.return_value = "mocked"

        resp = comps.client.request(
            "get",
            "http://example.com",
            json={},
        )
        assert resp.status_code == 200

    comps.urllib_request.Request.assert_called_once_with(
        "http://example.com",
        data=b"{}",
        headers={
            "Content-Type": "application/json",
        },
        method="GET",
    )


def test_form_data():
    """Test for a form data."""
    with patched_client(response=UrllibResponse(json={"k": "v"})) as comps:
        comps.urllib_request.Request.return_value = "mocked"

        resp = comps.client.request(
            "post",
            "http://example.com",
            data={"k": "v"},
        )
        assert resp.status_code == 200

    comps.urllib_request.Request.assert_called_once_with(
        "http://example.com",
        data=b"k=v",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )


def test_query_params():
    """Test for a query params."""
    with patched_client(response=UrllibResponse(json={"k": "v"})) as comps:
        comps.urllib_request.Request.return_value = "mocked"

        resp = comps.client.request(
            "get", "http://example.com", params={"p": "hello/world"}
        )
        assert resp.status_code == 200

    comps.urllib_request.Request.assert_called_once_with(
        "http://example.com?p=hello%2Fworld",
        method="GET",
        data=None,
        headers={},
    )
