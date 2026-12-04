"""Tests for the API client."""

import typing

import pytest

from httprest.http import HTTPResponse, Timeout

from .fakes import FakeHTTPClient, build_api


def test_api_call():
    """Test API call."""
    comps = build_api(
        base_url="http://fake.com/",
        http_client=FakeHTTPClient(responses=[HTTPResponse(200, b"", {})]),
    )
    comps.api.make_call()

    assert comps.http_client.history == [
        {
            "_method": "_request",
            "headers": {"h": "v"},
            "json": {"k": "v"},
            "method": "POST",
            "url": "http://fake.com/example/endpoint/",
        },
    ]


def test_api_call_with_timeout():
    """Test API call with a per-request timeout.

    The timeout must be passed to the HTTP client.
    """
    comps = build_api(
        base_url="http://fake.com/",
        http_client=FakeHTTPClient(responses=[HTTPResponse(200, b"", {})]),
    )
    comps.api.make_call(timeout=Timeout(connect=1, read=2))

    assert comps.http_client.history == [
        {
            "_method": "_request",
            "headers": {"h": "v"},
            "json": {"k": "v"},
            "method": "POST",
            "url": "http://fake.com/example/endpoint/",
            "timeout": Timeout(connect=1, read=2),
        },
    ]


@pytest.mark.parametrize("endpoint", ["", None])
def test_url_without_endpoint(endpoint: typing.Optional[str]):
    """Test for request URL when endpoint is not specified.

    The base URL must be used.
    """
    base = "http://fake.com/"
    comps = build_api(
        base_url=base,
        http_client=FakeHTTPClient(responses=[HTTPResponse(200, b"", {})]),
    )
    comps.api.make_call(endpoint=endpoint)
    assert comps.http_client.history[0]["url"] == base


@pytest.mark.parametrize(
    ["base_url", "endpoint", "result_url"],
    [
        ("http://fake.com", "endpoint", "http://fake.com/endpoint"),
        ("http://fake.com", "/endpoint", "http://fake.com/endpoint"),
        ("http://fake.com/api", "endpoint", "http://fake.com/api/endpoint"),
        ("http://fake.com/api", "/endpoint", "http://fake.com/api/endpoint"),
        ("http://fake.com/api/", "endpoint", "http://fake.com/api/endpoint"),
        ("http://fake.com/api/", "/endpoint", "http://fake.com/api/endpoint"),
    ],
)
def test_base_url_and_endpoint_combinations(
    base_url: str, endpoint: str, result_url: str
):
    """Test base_url + endpoint combinations."""
    comps = build_api(
        base_url=base_url,
        http_client=FakeHTTPClient(responses=[HTTPResponse(200, b"", {})]),
    )
    comps.api.make_call(endpoint=endpoint)

    assert comps.http_client.history == [
        {
            "_method": "_request",
            "headers": {"h": "v"},
            "json": {"k": "v"},
            "method": "POST",
            "url": result_url,
        },
    ]
