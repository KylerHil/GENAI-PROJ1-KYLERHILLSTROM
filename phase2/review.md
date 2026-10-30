# Phase 2 review — function-body completion (baseline model)

Decoding: {'max_new_tokens': 200, 'temperature': 0.2, 'top_k': 50, 'seed': 1337}; prompt = last ≤300 tokens of the file up to the end of the docstring (no trailing newline); completion cut where the function ends.

Judge each as **accept** (as-is), **edit** (accept after small edits), or **reject**, using the rubric in docs/phase2-use.md, then fill `decision`, `note`, `minutes_to_check` in phase2/results.csv.

## 01_Response_is_success (short) — `Response.is_success`

Source: `httpx@26d48e0634:httpx/_models.py:732` · prompt 286 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    @property
    def is_success(self) -> bool:
        """
        A property which is `True` for 2xx status codes, `False` otherwise.
        """
```

**Model body:**
```python

        return self.is_success
```

**Real body:**
```python
        return codes.is_success(self.status_code)
```

## 02__same_origin (short) — `_same_origin`

Source: `httpx@26d48e0634:httpx/_client.py:83` · prompt 295 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def _same_origin(url: URL, other: URL) -> bool:
    """
    Return 'True' if the given URLs share the same origin.
    """
```

**Model body:**
```python

    if url.scheme == "https":
        return False

    return _same_origin(url)
```

**Real body:**
```python
    return (
        url.scheme == other.scheme
        and url.host == other.host
        and _port_or_default(url) == _port_or_default(other)
    )
```

## 03__normalize_header_value (short) — `_normalize_header_value`

Source: `httpx@26d48e0634:httpx/_models.py:74` · prompt 300 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def _normalize_header_value(value: str | bytes, encoding: str | None = None) -> bytes:
    """
    Coerce str/bytes into a strictly byte-wise HTTP header value.
    """
```

**Model body:**
```python

    if isinstance(value, str):
        return value
    return value
```

**Real body:**
```python
    if isinstance(value, bytes):
        return value
    if not isinstance(value, str):
        raise TypeError(f"Header value must be str or bytes, not {type(value)}")
    return value.encode(encoding or "ascii")
```

## 04_Headers_get (short) — `Headers.get`

Source: `httpx@26d48e0634:httpx/_models.py:242` · prompt 288 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def get(self, key: str, default: typing.Any = None) -> typing.Any:
        """
        Return a header value. If multiple occurrences of the header occur
        then concatenate them together with commas.
        """
```

**Model body:**
```python

        return self._list.get(key, default)
```

**Real body:**
```python
        try:
            return self[key]
        except KeyError:
            return default
```

## 05_Response_charset_encoding (short) — `Response.charset_encoding`

Source: `httpx@26d48e0634:httpx/_models.py:689` · prompt 293 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    @property
    def charset_encoding(self) -> str | None:
        """
        Return the encoding, as specified by the Content-Type header.
        """
```

**Model body:**
```python

        return self._charset
```

**Real body:**
```python
        content_type = self.headers.get("Content-Type")
        if content_type is None:
            return None

        return _parse_content_type_charset(content_type)
```

## 06__guess_content_type (short) — `_guess_content_type`

Source: `httpx@26d48e0634:httpx/_multipart.py:45` · prompt 291 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def _guess_content_type(filename: str | None) -> str | None:
    """
    Guesses the mimetype based on a filename. Defaults to `application/octet-stream`.

    Returns `None` if `filename` is `None` or empty.
    """
```

**Model body:**
```python

    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    if filename is None:
        return None
    return None
```

**Real body:**
```python
    if filename:
        return mimetypes.guess_type(filename)[0] or "application/octet-stream"
    return None
```

## 07_URL_join (short) — `URL.join`

Source: `httpx@26d48e0634:httpx/_urls.py:354` · prompt 298 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def join(self, url: URL | str) -> URL:
        """
        Return an absolute URL, using this URL as the base.

        Eg.

        url = httpx.URL("https://www.example.com/test")
        url = url.join("/new/path")
        assert url == "https://www.example.com/new/path"
        """
```

**Model body:**
```python

        return URL(self, **kwargs)
```

**Real body:**
```python
        from urllib.parse import urljoin

        return URL(urljoin(str(self), str(URL(url))))
```

## 08_QueryParams_remove (short) — `QueryParams.remove`

Source: `httpx@26d48e0634:httpx/_urls.py:567` · prompt 298 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def remove(self, key: str) -> QueryParams:
        """
        Return a new QueryParams instance, removing the value of a key.

        Usage:

        q = httpx.QueryParams("a=123")
        q = q.remove("a")
        assert q == httpx.QueryParams("")
        """
```

**Model body:**
```python

        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx.QueryParams("a=123")
        q = q.add("a", "456")
        assert q == httpx
```

**Real body:**
```python
        q = QueryParams()
        q._dict = dict(self._dict)
        q._dict.pop(str(key), None)
        return q
```

## 09_primitive_value_to_str (medium) — `primitive_value_to_str`

Source: `httpx@26d48e0634:httpx/_utils.py:15` · prompt 123 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def primitive_value_to_str(value: PrimitiveData) -> str:
    """
    Coerce a primitive data type into a string value.

    Note that we prefer JSON-style 'true'/'false' for boolean values here.
    """
```

**Model body:**
```python

    return str(value)
```

**Real body:**
```python
    if value is True:
        return "true"
    elif value is False:
        return "false"
    elif value is None:
        return ""
    return str(value)
```

## 10__is_https_redirect (medium) — `_is_https_redirect`

Source: `httpx@26d48e0634:httpx/_client.py:62` · prompt 289 tokens · parses: **no**

**Signature + docstring (end of prompt):**
```python
def _is_https_redirect(url: URL, location: URL) -> bool:
    """
    Return 'True' if 'location' is a HTTPS upgrade of 'url'
    """
```

**Model body:**
```python

    if url is None:
        return False
    if location is None:
        return False
    if location is None:
        return False
    if location is None:
        return False
    if location is None:
        return False
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return False
    if location is None:
        return False
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return True
    if location is None:
        return False
    if location is None:
        return False
    if location is None:
        return True
    if location is None:
        return True
    if
```

**Real body:**
```python
    if url.host != location.host:
        return False

    return (
        url.scheme == "http"
        and _port_or_default(url) == 80
        and location.scheme == "https"
        and _port_or_default(location) == 443
    )
```

## 11_Headers_items (medium) — `Headers.items`

Source: `httpx@26d48e0634:httpx/_models.py:216` · prompt 295 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def items(self) -> typing.ItemsView[str, str]:
        """
        Return `(key, value)` items of headers. Concatenate headers
        into a single comma separated value when a key occurs multiple times.
        """
```

**Model body:**
```python

        return self._list.items()
```

**Real body:**
```python
        values_dict: dict[str, str] = {}
        for _, key, value in self._list:
            str_key = key.decode(self.encoding)
            str_value = value.decode(self.encoding)
            if str_key in values_dict:
                values_dict[str_key] += f", {str_value}"
            else:
                values_dict[str_key] = str_value
        return values_dict.items()
```

## 12_Response_encoding (medium) — `Response.encoding`

Source: `httpx@26d48e0634:httpx/_models.py:653` · prompt 295 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    @property
    def encoding(self) -> str | None:
        """
        Return an encoding to use for decoding the byte content into text.
        The priority for determining this is given by...

        * `.encoding = <>` has been set explicitly.
        * The encoding as specified by the charset parameter in the Content-Type header.
        * The encoding as determined by `default_encoding`, which may either be
          a string like "utf-8" indicating the encoding to use, or may be a callable
          which enables charset autodetection.
        """
```

**Model body:**
```python

        return self._content
```

**Real body:**
```python
        if not hasattr(self, "_encoding"):
            encoding = self.charset_encoding
            if encoding is None or not _is_known_encoding(encoding):
                if isinstance(self.default_encoding, str):
                    encoding = self.default_encoding
                elif hasattr(self, "_content"):
                    encoding = self.default_encoding(self._content)
            self._encoding = encoding or "utf-8"
        return self._encoding
```

## 13_Response_links (medium) — `Response.links`

Source: `httpx@26d48e0634:httpx/_models.py:842` · prompt 299 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    @property
    def links(self) -> dict[str | None, dict[str, str]]:
        """
        Returns the parsed header links of the response, if any
        """
```

**Model body:**
```python

        return self._cookies
```

**Real body:**
```python
        header = self.headers.get("link")
        if header is None:
            return {}

        return {
            (link.get("rel") or link.get("url")): link
            for link in _parse_header_links(header)
        }
```

## 14_percent_encoded (medium) — `percent_encoded`

Source: `httpx@26d48e0634:httpx/_urlparse.py:482` · prompt 300 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def percent_encoded(string: str, safe: str) -> str:
    """
    Use percent-encoding to quote a string.
    """
```

**Model body:**
```python

    if safe:
        return string.translate(safe)
    return "".join(map(str, safe))
```

**Real body:**
```python
    NON_ESCAPED_CHARS = UNRESERVED_CHARACTERS + safe

    # Fast path for strings that don't need escaping.
    if not string.rstrip(NON_ESCAPED_CHARS):
        return string

    return "".join(
        [char if char in NON_ESCAPED_CHARS else PERCENT(char) for char in string]
    )
```

## 15_Headers___getitem__ (medium) — `Headers.__getitem__`

Source: `httpx@26d48e0634:httpx/_models.py:284` · prompt 281 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def __getitem__(self, key: str) -> str:
        """
        Return a single header value.

        If there are multiple headers with the same key, then we concatenate
        them with commas. See: https://tools.ietf.org/html/rfc7230#section-3.2.2
        """
```

**Model body:**
```python

        return self._list.extend(headers._list)
```

**Real body:**
```python
        normalized_key = key.lower().encode(self.encoding)

        items = [
            header_value.decode(self.encoding)
            for _, header_key, header_value in self._list
            if header_key == normalized_key
        ]

        if items:
            return ", ".join(items)

        raise KeyError(key)
```

## 16_URLPattern_priority (medium) — `URLPattern.priority`

Source: `httpx@26d48e0634:httpx/_utils.py:206` · prompt 293 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    @property
    def priority(self) -> tuple[int, int, int]:
        """
        The priority allows URLPattern instances to be sortable, so that
        we can match from most specific to least specific.
        """
```

**Model body:**
```python

        return self.port
```

**Real body:**
```python
        port_priority = 0 if self.port is not None else 1
        # Longer hostnames should match first.
        host_priority = -len(self.host)
        # Longer schemes should match first.
        scheme_priority = -len(self.scheme)
        return (port_priority, host_priority, scheme_priority)
```

## 17_validate_path (long) — `validate_path`

Source: `httpx@26d48e0634:httpx/_urlparse.py:422` · prompt 283 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def validate_path(path: str, has_scheme: bool, has_authority: bool) -> None:
    """
    Path validation rules that depend on if the URL contains
    a scheme or authority component.

    See https://datatracker.ietf.org/doc/html/rfc3986.html#section-3.3
    """
```

**Model body:**
```python

    if has_scheme:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
    if has_authority:
        return None
```

**Real body:**
```python
    if has_authority:
        # If a URI contains an authority component, then the path component
        # must either be empty or begin with a slash ("/") character."
        if path and not path.startswith("/"):
            raise InvalidURL("For absolute URLs, path must be empty or begin with '/'")

    if not has_scheme and not has_authority:
        # If a URI does not contain an authority component, then the path cannot begin
        # with two slash characters ("//").
        if path.startswith("//"):
            raise InvalidURL("Relative URLs cannot have a path starting with '//'")

        # In addition, a URI reference (Section 4.1) may be a relative-path reference,
        # in which case the first path segment cannot contain a colon (":") character.
        if path.startswith(":"):
            raise InvalidURL("Relative URLs cannot have a path starting with ':'")
```

## 18_normalize_path (long) — `normalize_path`

Source: `httpx@26d48e0634:httpx/_urlparse.py:447` · prompt 272 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def normalize_path(path: str) -> str:
    """
    Drop "." and ".." segments from a URL path.

    For example:

        normalize_path("/path/./to/somewhere/..") == "/path/to"
    """
```

**Model body:**
```python

    if path.endswith("/"):
        raise InvalidURL("Invalid URLs, path must be empty or end with '/'")
```

**Real body:**
```python
    if "." not in path:
        return path

    components = path.split("/")

    # Fast return when no '.' or '..' components in the path.
    if "." not in components and ".." not in components:
        return path

    # https://datatracker.ietf.org/doc/html/rfc3986#section-5.2.4
    output: list[str] = []
    for component in components:
        if component == ".":
            pass
        elif component == "..":
            if output and output != [""]:
                output.pop()
        else:
            output.append(component)
    return "/".join(output)
```

## 19_BaseClient__redirect_method (long) — `BaseClient._redirect_method`

Source: `httpx@26d48e0634:httpx/_client.py:494` · prompt 288 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
    def _redirect_method(self, request: Request, response: Response) -> str:
        """
        When being redirected we may want to change the method of the request
        based on certain specs or browser behavior.
        """
```

**Model body:**
```python

        method = self._redirect_method(request, response)
        if method is None:
            return None
        return self._redirect_response(request, response)
```

**Real body:**
```python
        method = request.method

        # https://tools.ietf.org/html/rfc7231#section-6.4.4
        if response.status_code == codes.SEE_OTHER and method != "HEAD":
            method = "GET"

        # Do what the browsers do, despite standards...
        # Turn 302s into GETs.
        if response.status_code == codes.FOUND and method != "HEAD":
            method = "GET"

        # If a POST is responded to with a 301, turn it into a GET.
        # This bizarre behaviour is explained in 'requests' issue 1704.
        if response.status_code == codes.MOVED_PERMANENTLY and method == "POST":
            method = "GET"

        return method
```

## 20_peek_filelike_length (long) — `peek_filelike_length`

Source: `httpx@26d48e0634:httpx/_utils.py:95` · prompt 299 tokens · parses: yes

**Signature + docstring (end of prompt):**
```python
def peek_filelike_length(stream: typing.Any) -> int | None:
    """
    Given a file-like stream object, return its length in number of bytes
    without reading it into memory.
    """
```

**Model body:**
```python

    return _to_bytes(stream)
```

**Real body:**
```python
    try:
        # Is it an actual file?
        fd = stream.fileno()
        # Yup, seems to be an actual file.
        length = os.fstat(fd).st_size
    except (AttributeError, OSError):
        # No... Maybe it's something that supports random access, like `io.BytesIO`?
        try:
            # Assuming so, go to end of stream to figure out its length,
            # then put it back in place.
            offset = stream.tell()
            length = stream.seek(0, os.SEEK_END)
            stream.seek(offset)
        except (AttributeError, OSError):
            # Not even that? Sorry, we're doomed...
            return None

    return length
```

<!-- behavioral-evidence -->
## Automated behavioral evidence

These are targeted counterexamples, not accept/edit/reject judgments or exhaustive tests.

| Case | Input | Reference | Generated | Matches |
|---|---|---|---|---|
| 01_Response_is_success | 200 response | `True` | `RecursionError` | no |
| 02__same_origin | identical HTTPS origins | `True` | `False` | no |
| 03__normalize_header_value | string header | `b'abc'` | `'abc'` | no |
| 04_Headers_get | existing header | `'abc'` | `AttributeError` | no |
| 05_Response_charset_encoding | explicit charset | `'utf-8'` | `AttributeError` | no |
| 06__guess_content_type | text filename | `'text/plain'` | `None` | no |
| 06__guess_content_type | no filename | `None` | `None` | yes |
| 07_URL_join | relative URL | `'https://example.com/a/b'` | `NameError` | no |
| 08_QueryParams_remove | remove existing key | `'b=2'` | `UnboundLocalError` | no |
| 09_primitive_value_to_str | True | `'true'` | `'True'` | no |
| 09_primitive_value_to_str | False | `'false'` | `'False'` | no |
| 09_primitive_value_to_str | None | `''` | `'None'` | no |
| 09_primitive_value_to_str | 42 | `'42'` | `'42'` | yes |
| 09_primitive_value_to_str | 'abc' | `'abc'` | `'abc'` | yes |
| 10__is_https_redirect | — | — | SyntaxError | no |
| 11_Headers_items | header items | `[('x', 'abc')]` | `AttributeError` | no |
| 12_Response_encoding | UTF-8 content | `'utf-8'` | `b'abc'` | no |
| 13_Response_links | no Link header | `{}` | `AttributeError` | no |
| 14_percent_encoded | space, empty safe | `'a%20b'` | `''` | no |
| 14_percent_encoded | slash safe | `'a%20b/c'` | `'a b/c'` | no |
| 15_Headers___getitem__ | existing header | `'abc'` | `NameError` | no |
| 16_URLPattern_priority | HTTPS pattern | `(1, -11, -5)` | `None` | no |
| 17_validate_path | invalid absolute path | `InvalidURL` | `None` | no |
| 17_validate_path | valid absolute path | `None` | `None` | yes |
| 18_normalize_path | dot segments | `'/b'` | `None` | no |
| 18_normalize_path | trailing slash | `'/a/'` | `InvalidURL` | no |
| 19_BaseClient__redirect_method | POST with 302 | `'GET'` | `RecursionError` | no |
| 20_peek_filelike_length | three-byte stream | `3` | `NameError` | no |
