import hashlib
from pathlib import Path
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


def fetch_xlsx(
    url: str,
    *,
    sheet_name,
    skiprows: int | list[int] | None = None,
    timeout: int = 60,
    headers: dict | None = None,
    refresh: bool = False
) -> pd.DataFrame | dict[str, pd.DataFrame]:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    path = cache_path(url)
    if not path.exists() or refresh:
        resp = requests.get(url, headers=headers or _HEADERS, timeout=timeout,verify=False)
        resp.raise_for_status()
        path.write_bytes(resp.content)
    return pd.read_excel(
        path,
        engine="openpyxl",
        sheet_name=sheet_name,
        skiprows=skiprows,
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