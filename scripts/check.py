"""Реальные HTTP-запросы к локальному сервису."""
import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

count = 0


def call(method, path, expected=200, token=None, **data):
    global count
    url = "http://127.0.0.1:8000" + (path if path == "/health" else "/api/v1" + path)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data else None
    for attempt in range(3):
        try:
            response = urlopen(Request(url, body, headers, method=method), timeout=15)
        except HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            status = response.status
        if status == 429 and attempt < 2:
            print("Достигнут лимит входа. Жду 61 секунду.", flush=True)
            time.sleep(61)
            continue
        if status != expected:
            raise SystemExit(f"Ошибка {method} {path}: ожидался {expected}, получен {status}")
        result = json.loads(raw) if raw else None
        if status == 204:
            assert not raw
        if status >= 400:
            assert result["error"]["code"] and result["error"]["message"]
        count += 1
        return result


def main():
    assert call("GET", "/health") == {"status": "ok"}
    print(f"Успешно проверено запросов: {count}. Ошибок нет.")


if __name__ == "__main__":
    main()
