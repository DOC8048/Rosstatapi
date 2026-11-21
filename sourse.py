import hashlib
import json
from pathlib import Path
from time import time
from typing import ClassVar

import pandas as pd
import requests
import urllib3

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}

CACHE = Path.home() / ".cache" / "rosstat"
CACHE.mkdir(parents=True, exist_ok=True)


def cache_path(url: str) -> Path:
    key = hashlib.md5(url.encode()).hexdigest()
    return CACHE / f"{key}.xlsx"

def _meta_path(url: str) -> Path:
    return cache_path(url).with_suffix(".meta.json")

def _save(resp, path: Path, meta_path: Path) -> None:
    path.write_bytes(resp.content)
    meta_path.write_text(json.dumps({
        "etag": resp.headers.get("ETag"),
        "last_modified": resp.headers.get("Last-Modified"),
        "downloaded_at": time(),
    }))

def fetch_xlsx(
    url: str,
    *,
    sheet_name = None,
    skiprows: int | list[int] | None = None,
    timeout: int = 60,
    headers: dict | None = None,
    refresh: bool = False,
    ttl_days=30
) -> pd.DataFrame | dict[str, pd.DataFrame]:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    path, meta_path = cache_path(url), _meta_path(url)
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    need_download = refresh or not path.exists()
    if need_download == False:
        too_old = (time() - path.stat().st_mtime) > ttl_days * 86400
        if too_old:
            need_download = True
        else:
            try:
                etag = meta.get('etag')
                if etag:
                    resp = requests.get(url, headers={**(headers or _HEADERS), "If-None-Match": etag}, timeout=timeout,verify=False)
                    print(resp.status_code)
                    if resp.status_code == 200:          # обновилось — перезаписываем кеш
                       _save(resp, path, meta_path) 
                    elif resp.status_code != 304:        # не 200 и не 304 — что-то сломалось
                        resp.raise_for_status()
            except requests.RequestException:
                need_download = False
    
    if need_download == True:
        resp = requests.get(url, headers=headers or _HEADERS,
                            timeout=timeout, verify=False)
        resp.raise_for_status()
        _save(resp, path, meta_path)

    return pd.read_excel(
        path,
        engine="openpyxl",
        sheet_name=sheet_name, 
        skiprows=skiprows
    )


class RosstatWorkbook:
    URL: ClassVar[str] = ''

    def __init__(self, url: str | None = None):
        self.url = url or self.URL
        self._sheets: dict[str, pd.DataFrame] | None = None

    @property
    def sheets(self) -> dict[str, pd.DataFrame]:
        if self._sheets is None:
            self._sheets = fetch_xlsx(url= self.url,sheet_name=None)   # pyright: ignore[reportAttributeAccessIssue]
        return self._sheets # type: ignore

gg = fetch_xlsx(url="https://rosstat.gov.ru/storage/mediabank/VVP_kvartal_s-1995-2026.xlsx")
