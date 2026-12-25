# httprest
`httprest` is a minimalistic framework for communicating with REST APIs.
Its goal is to reduce a boilerplate code required to communicate with APIs.
  * It has the `http` package exposing an HTTP client interface. There is also a client implementation that uses `urllib` under the hood. So no need to use extra libraries like `requests`
  * It has the `api.API` class which may be overridden and used to make API calls

## Usage
```python
from httprest import API

class MyAPI(API):
    def operation(self):
        result = self._request("POST", "/operation/endpoint", json={...})
        if result.ok:
            print(result.json)

api = MyAPI("http://api.com")
api.operation()
```

## Installation
```bash
pip install httprest
```


## HTTP client
The library exposes an `HTTPClient` interface and provides two implementations for it:
  1. `http.urllib_client.UrllibHTTPClient`: the default implementation, uses the `urllib` library under the hood
  2. `http.requests_client.RequestsHTTPClient`: uses the `requests` library under the hood

### Timeouts
A default timeout may be set for the HTTP client and overridden for a single request:
```python
from httprest import API
from httprest.http import Timeout
from httprest.http.urllib_client import UrllibHTTPClient

class MyAPI(API):
    def slow_operation(self):
        # this request only: 60 seconds instead of the default 5
        return self._request("GET", "/slow", timeout=Timeout(read=60))

api = MyAPI("http://api.com", http_client=UrllibHTTPClient(Timeout(read=5)))
```

The per-request timeout replaces the default one as a whole: the values are not merged.
Pass `Timeout()` to perform a request without a timeout.

When a request times out, `HTTPConnectTimeoutError` or `HTTPReadTimeoutError` from `http.errors` is raised. Both are subclasses of `HTTPTimeoutError`.

**Note**: `urllib` supports a single timeout, so `UrllibHTTPClient` uses the `read` value both for connecting and reading and ignores `connect`.

### Custom HTTP client
```python
from httprest.http import HTTPClient, HTTPResponse

class MyHTTPClient(HTTPClient):
    def _request(...) -> HTTPResponse
```

`_request` receives the `timeout` to use for the request: the per-request one or, if it was not provided, the client's default one.

And then you simply use it in the API client:
```python

api = MyAPI(..., http_client=MyHTTPClient())
```

### Fake client
The library provides the `http.fake_client` module containing `FakeHTTPClient` class.
That class may be used for API testing. Example:
```python
from httprest.http.fake_client import FakeHTTPClient, HTTPResponse

http_client = FakeHTTPClient(responses=[HTTPResponse(200, b"", headers={})])
api = MyAPI(..., http_client=http_client)
api.operation()
# assert your expectations here
assert http_client.history == [...]
```

## Logging
The library logs every request as `METHOD url` at `DEBUG` with the `httprest.http.base` logger.
It does not configure logging. To see the line, set the level of the `httprest` logger in the application:
```python
import logging

logging.getLogger("httprest").setLevel(logging.DEBUG)
```
