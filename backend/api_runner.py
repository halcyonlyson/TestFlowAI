"""Only public HTTPS, one pinned address and no ambient credentials."""
import asyncio
import ipaddress
import json
import re
import socket
import time
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

TIMEOUT = 5
MAX_BODY = 65536
MAX_REQUEST = 16384
SENSITIVE = re.compile(
    r"auth|cookie|passw|passwd|pwd|secret|token|credential|api.?key|access.?key|session|"
    r"bearer|private.?key|signature|client.?key|csrf|jwt|://|[a-z0-9_-]{32,}|"
    r"\b(?:key|login|username|pin|pass|apikey|sid|access|refresh|basic)\b|"
    r"gh[pousr]_|sk-[a-z0-9_-]{12,}|AKIA[A-Z0-9]{16}|eyJ[a-z0-9_-]+\.", re.I)
ENDPOINT = re.compile(
    r"(?=.{1,240}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}"
    r"/(?:[a-zA-Z0-9_~-]+(?:/[a-zA-Z0-9_~-]+)*/?)?")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


def endpoint(value):
    if not ENDPOINT.fullmatch(value) or SENSITIVE.search(value):
        raise ValueError("Use a public hostname/path without credentials")
    if value.split("/")[0].endswith((".local", ".internal", ".localhost", ".home.arpa")):
        raise ValueError("Public DNS name required")
    return value


class Targets(Strict):
    targets: list[str] = Field(max_length=30)

    @model_validator(mode="after")
    def validate_targets(self):
        if len({endpoint(t) for t in self.targets}) != len(self.targets):
            raise ValueError("Duplicate target")
        return self


class Assertion(Strict):
    kind: Literal["status", "response_ms", "valid_json", "field_equals", "contains"]
    field: str = ""
    expected: JsonValue = None

    @model_validator(mode="after")
    def validate_rule(self):
        value = self.expected
        if self.kind in ("status", "response_ms"):
            low, high = (100, 599) if self.kind == "status" else (1, TIMEOUT * 1000)
            if type(value) is not int or not low <= value <= high:
                raise ValueError("Invalid threshold")
        if self.kind == "contains" and not (isinstance(value, str) and 0 < len(value) <= 256):
            raise ValueError("Invalid text")
        if self.kind == "field_equals" and (
            not re.fullmatch(r"[\w-]+(?:\.[\w-]+){0,9}", self.field)
            or "expected" not in self.model_fields_set or isinstance(value, (dict, list))
        ):
            raise ValueError("Expected scalar and dotted field path")
        if self.kind != "field_equals" and self.field:
            raise ValueError("Unexpected path")
        if self.kind == "valid_json" and value is not None:
            raise ValueError("Unexpected value")
        return self


class Config(Strict):
    target: str
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    headers: dict[str, str] = Field(default_factory=dict, max_length=8)
    query: dict[str, str] = Field(default_factory=dict, max_length=30)
    body: JsonValue = None
    assertions: list[Assertion] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def public_input(self):
        endpoint(self.target)
        allowed = {"accept", "accept-language", "content-type", "x-test-id"}
        if self.method == "GET" and self.body is not None:
            raise ValueError("GET body")
        if len({k.lower() for k in self.headers}) != len(self.headers):
            raise ValueError("Duplicate header")
        for key, value in self.headers.items():
            if key.lower() not in allowed or not re.fullmatch(r"[!-~][ -~]{0,126}[!-~]|[!-~]", value):
                raise ValueError("Invalid header")
            if key.lower() == "content-type" and value != "application/json":
                raise ValueError("Only JSON")
        if any(not re.fullmatch(r"[a-zA-Z][\w.-]{0,49}", k) for k in self.query):
            raise ValueError("Invalid parameter")
        raw = self.model_dump_json()
        if len(raw.encode()) > MAX_REQUEST or SENSITIVE.search(raw) or "\\u0000" in raw:
            raise ValueError("Only small public fixtures are allowed")
        return self


def public_ip(records):
    addresses = [ipaddress.ip_address(item[4][0]) for item in records]
    if not addresses or any(not ip.is_global or ip.is_multicast or ip.is_reserved
                            or (ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo))
                            for ip in addresses):
        raise ValueError("Non-public target")
    return str(addresses[0])


async def resolve(host):
    records = await asyncio.get_running_loop().getaddrinfo(
        host + ".", 443, type=socket.SOCK_STREAM)
    return public_ip(records)


def field_matches(data, rule):
    for key in rule.field.split("."):
        if isinstance(data, dict) and key in data:
            data = data[key]
        elif isinstance(data, list) and key.isascii() and key.isdigit() and int(key) < len(data):
            data = data[int(key)]
        else:
            return False
    return type(data) is type(rule.expected) and data == rule.expected


def invalid_number(_):
    raise ValueError("Invalid JSON")


def evaluate(rules, status, duration, content):
    try:
        data = json.loads(content.decode("utf8"), parse_constant=invalid_number)
        valid = True
    except (ValueError, RecursionError):
        valid, data = False, None
    checks = {
        "status": lambda r: status == r.expected,
        "response_ms": lambda r: duration <= r.expected,
        "contains": lambda r: r.expected.encode() in content,
        "valid_json": lambda r: valid,
        "field_equals": lambda r: valid and field_matches(data, r),
    }
    return [{"kind": r.kind, "passed": checks[r.kind](r)} for r in rules]


async def run(config, transport=None):
    start = time.monotonic()
    result = {"method": config.method, "status": None, "error": None,
              "assertions": [{"kind": a.kind, "passed": None} for a in config.assertions]}
    try:
        async with asyncio.timeout(TIMEOUT):
            host = config.target.split("/", 1)[0]
            address = await resolve(host)
            url = httpx.URL("https://" + config.target).copy_with(host=address)
            request = httpx.Request(
                config.method, url, params=config.query, json=config.body,
                headers={**config.headers, "host": host, "accept-encoding": "identity"},
                extensions={"sni_hostname": host, "timeout": httpx.Timeout(TIMEOUT).as_dict()})
            size = len(request.url.raw_path) + len(request.content)
            if size + sum(len(k) + len(v) + 4 for k, v in request.headers.raw) > MAX_REQUEST:
                raise OverflowError
            # Direct transport avoids redirects, cookie jars and HTTPX URL logging.
            async with transport or httpx.AsyncHTTPTransport(trust_env=False) as client:
                response = await client.handle_async_request(request)
                try:
                    result["status"] = response.status_code
                    if 300 <= response.status_code < 400:
                        result["error"] = "Redirect refused"
                    elif response.headers.get("content-encoding", "identity").lower() != "identity":
                        result["error"] = "Unsupported encoding"
                    else:
                        content = bytearray()
                        if response.is_stream_consumed:
                            content.extend(response.content)
                        else:
                            async for chunk in response.aiter_raw():
                                if len(content) + len(chunk) > MAX_BODY:
                                    raise BufferError
                                content.extend(chunk)
                        if len(content) > MAX_BODY:
                            raise BufferError
                finally:
                    await response.aclose()
    except (httpx.TimeoutException, TimeoutError):
        result["error"] = "Timeout"
    except BufferError:
        result["error"] = "Response too large"
    except OverflowError:
        result["error"] = "Request too large"
    except (ValueError, httpx.HTTPError, OSError):
        result["error"] = "Connection failed or target blocked"
    result["duration_ms"] = round((time.monotonic() - start) * 1000, 2)
    if not result["error"]:
        result["assertions"] = evaluate(config.assertions, result["status"], result["duration_ms"], content)
    # Preserve numeric thresholds, never free-text expectations or raw responses.
    for check, rule in zip(result["assertions"], config.assertions):
        if rule.kind in ("status", "response_ms"):
            check["expected"] = rule.expected
    return result
