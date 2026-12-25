"""Tests for the base HTTP client."""

import logging

import pytest

from httprest.http import HTTPResponse
from httprest.http.fake_client import FakeHTTPClient


def _make_request() -> None:
    client = FakeHTTPClient(responses=[HTTPResponse(200, b"", {})])
    client.request("post", "http://fake.com/endpoint")


def test_request_is_logged_at_debug(caplog: pytest.LogCaptureFixture):
    """Test that the request is logged.

    It must be logged at DEBUG by the logger of the module.
    """
    with caplog.at_level(logging.DEBUG, logger="httprest"):
        _make_request()

    assert caplog.record_tuples == [
        (
            "httprest.http.base",
            logging.DEBUG,
            "POST http://fake.com/endpoint",
        ),
    ]


def test_request_is_not_logged_at_info(caplog: pytest.LogCaptureFixture):
    """Test that the request is not logged at INFO."""
    with caplog.at_level(logging.INFO):
        _make_request()

    assert not caplog.records


def test_request_log_level_is_set_by_library_name(
    caplog: pytest.LogCaptureFixture,
):
    """Test that the level of the line is set by the name of the library.

    An application that logs everything at DEBUG must be able to turn
    the line off for the library alone.
    """
    with (
        caplog.at_level(logging.DEBUG),
        caplog.at_level(logging.INFO, logger="httprest"),
    ):
        _make_request()

    assert not caplog.records


def test_request_does_not_configure_root_logger(
    monkeypatch: pytest.MonkeyPatch,
):
    """Test that the request does not configure the root logger.

    `logging.info` and the like call `logging.basicConfig` when the root
    logger has no handlers. A later `logging.basicConfig` of the application
    then does nothing.
    """
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", [])

    _make_request()

    assert not root.handlers
