
from dataclasses import dataclass
from functools import cache
from typing import Literal

import pandas as pd

from sourse import RosstatWorkbook
from utilits import annual, quarterly


@dataclass(frozen=True)
class SheetSpec:
    name: str
    key: str
    doc: str
    season: bool=False

_SHEETS: list[SheetSpec] = [
	SheetSpec(name='1',key='gdp_1995_2011', doc='ВВП в текущих ценах, млрд. руб, до 1998г. -трлн.руб '),
    SheetSpec('2','gdp_2011_now','ВВП (в текущих ценах, млрд.руб.) 2011-2026гг.'),
    SheetSpec('3','gdp_1995_2011_2008p','ВВП (в ценах 2008 г., млрд.руб.), 1995-2011гг.'),
    SheetSpec('4','gdp_1995_2011_2008p','ВВП (в ценах 2008 г. с исключением сезонного фактора, млрд.руб.) 1995-2011гг.',season=True),
    SheetSpec('5','gdp_2011_2015_2011p','ВВП (в ценах 2011 г., млрд.руб.) 2011-2015гг.'),
    SheetSpec('6','gdp_2011_2016_2011p','ВВП (в ценах 2011 г. с исключением сезонного фактора, млрд.руб.) 2011-2016гг.',season=True),
    SheetSpec('7','gdp_2011_2022_2016p','ВВП (в ценах 2016 г., млрд.руб.) 2011-2022гг.'),
    SheetSpec('8','gdp_2011_2022_2016p','ВВП (в ценах 2016 г. с исключением сезонного фактора, млрд.руб.) 2011-2022гг.',season=True),
    SheetSpec('9','gdp_2011_now_2021p','ВВП (в ценах 2021 г., млрд.руб.) 2011-2026гг.'),
    SheetSpec('10','gdp_2011_now_2021p','ВВП (в ценах 2021 г. с исключением сезонного фактора, млрд.руб.) 2011-2026гг.', season=True)
]

GdpKey = Literal[
    'gdp_1995_2011', 
    'gdp_2011_now', 
    'gdp_1995_2011_2008p',
    'gdp_2011_2015_2011p',
    'gdp_2011_2016_2011p',
    'gdp_2011_2022_2016p',
    'gdp_2011_now_2021p'
    ]
Freq = Literal["quarterly", "annual"]


class GDP(RosstatWorkbook):
    URL = "https://rosstat.gov.ru/storage/mediabank/VVP_kvartal_s-1995-2026.xlsx"
    
    def _find(self, key:str, season: bool):
        for spec in _SHEETS:
            if spec.key == key or spec.season == season:
                return spec
        raise KeyError(f"Нет листа с ключом {key!r}")

    @cache  # noqa: B019
    def get(self, key:GdpKey, freq: Freq = 'quarterly'):
        """Данные по листу: quarterly — квартальные, annual — годовые."""
        spec = self._find(key,season=True)

        df_quarterly = quarterly(self.sheets[spec.name].copy())
        if freq =="annual":
            return annual(df_quarterly)
        return df_quarterly

    def available_sheets(self) -> pd.DataFrame:
        """Возвращает таблицу со списком всех доступных данных и их описанием."""
        return pd.DataFrame([s.__dict__ for s in _SHEETS]).rename(columns={"name": "Лист", "key": "Ключ", "doc": "Описание"})
