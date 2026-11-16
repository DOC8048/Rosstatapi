
from functools import cached_property
from typing import ClassVar

import pandas as pd

from sourse import fetch_xlsx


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
# gf = RosstatWorkbook()
# print(gf.sheets['2'])

# gdp.py — тут разводим по листам
class GDP(RosstatWorkbook):
    URL = "https://rosstat.gov.ru/storage/mediabank/VVP_kvartal_s-1995-2026.xlsx"
    @cached_property
    def quarterly(self):
        df = self.sheets['2'].copy()
        df.columns = df.iloc[1]
        df = df.drop([0,1,4,5,6])
        df = df.reset_index(drop=True)
        df = df.T
        df.index.name = 'Год'
        df = df.reset_index()
        df.columns = ["Год", "Квартал", "ВВП"]
        df["Год"] = df["Год"].astype(str).str.extract(r"(\d{4})")[0] 
        df["Год"] = df["Год"].ffill().astype(int)                                 
        df = df[df["Квартал"].astype(str).str.contains("квартал", case=False)]
        df["ВВП"] = pd.to_numeric(df["ВВП"], errors="coerce")
        return df

    @cached_property
    def annual(self):
        df = self.quarterly.groupby("Год", as_index=False)["ВВП"].sum().round(2)
        df = df.reset_index(drop=True)
        return df

gf = GDP()
print(gf.quarterly)
print(gf.annual)