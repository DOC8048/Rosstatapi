from dataclasses import dataclass
from typing import Literal, overload

import pandas as pd

from sourse import RosstatWorkbook
from utilits import annual, quarterly


@dataclass(frozen=True)
class SheetSpec:
    name: str
    doc: str
    can_aggregate: bool = True

_SHEETS: dict[tuple[str, bool], SheetSpec] = {
    # Текущие цены (без сезонности)
    ('gdp_1995_2011', False): SheetSpec('1', 'ВВП в текущих ценах, млрд. руб, до 1998г. -трлн.руб'),
    ('gdp_2011_now', False): SheetSpec('2', 'ВВП (в текущих ценах, млрд.руб.) 2011-2026гг.'),
    
    # Цены 2008 года
    ('gdp_1995_2011_2008p', False): SheetSpec('3', 'ВВП (в ценах 2008 г., млрд.руб.), 1995-2011гг.'),
    ('gdp_1995_2011_2008p', True):  SheetSpec('4', 'ВВП (в ценах 2008 г. с искл. сезонного фактора), 1995-2011гг.'),
    
    # Цены 2011 года
    ('gdp_2011_2015_2011p', False): SheetSpec('5', 'ВВП (в ценах 2011 г., млрд.руб.) 2011-2015гг.'),
    ('gdp_2011_2016_2011p', True):  SheetSpec('6', 'ВВП (в ценах 2011 г. с искл. сезонного фактора) 2011-2016гг.'),
    
    # Цены 2016 года
    ('gdp_2011_2022_2016p', False): SheetSpec('7', 'ВВП (в ценах 2016 г., млрд.руб.) 2011-2022гг.'),
    ('gdp_2011_2022_2016p', True):  SheetSpec('8', 'ВВП (в ценах 2016 г. с искл. сезонного фактора) 2011-2022гг.'),
    
    # Цены 2021 года
    ('gdp_2011_now_2021p', False): SheetSpec('9', 'ВВП (в ценах 2021 г., млрд.руб.) 2011-2026гг.'),
    ('gdp_2011_now_2021p', True):  SheetSpec('10', 'ВВП (в ценах 2021 г. с искл. сезонного фактора) 2011-2026гг.'),

    # Индексы физического обьема ВВП
    ('index_physical_gdp_1996_2011', False): SheetSpec('11','Индексы физического объема валового внутреннего продукта (в процентах к соответствующему кварталу предыдущего года) 1996-2011гг.', can_aggregate=False),
    ('index_physical_gdp_2012_now', False): SheetSpec('12','Индексы физического объема валового внутреннего продукта (в процентах к соответствующему кварталу предыдущего года) 2012-2026гг.',can_aggregate=False),

    # Дефляторы
    ('deflator_gdp_1996_2011', False): SheetSpec('13','Индексы - дефляторы валового внутреннего продукта (в процентах к предыдущему году) 1996-2011гг.',can_aggregate=False),
    ('deflator_gdp_2012_now', False): SheetSpec('14','Индексы - дефляторы валового внутреннего продукта (в процентах к предыдущему году) 2012-2026гг.',can_aggregate=False),
}

IndexKey = Literal[
    'index_physical_gdp_1996_2011',
    'index_physical_gdp_2012_now',
    'deflator_gdp_1996_2011',
    'deflator_gdp_2012_now']
RegularKey = Literal[
    'gdp_1995_2011', 
    'gdp_2011_now', 
    'gdp_1995_2011_2008p',
    'gdp_2011_2015_2011p',
    'gdp_2011_2016_2011p',
    'gdp_2011_2022_2016p',
    'gdp_2011_now_2021p', 
]
GdpKey = IndexKey | RegularKey

Freq = Literal["quarterly", "annual"]


class GDP(RosstatWorkbook):
    URL = "https://rosstat.gov.ru/storage/mediabank/VVP_kvartal_s-1995-2026.xlsx"

    def __init__(self, url: str | None = None):
        super().__init__(url)
        # 1. Создаем пустой словарь для кеша при создании объекта
        self._get_cache: dict[tuple[str, str, bool], pd.DataFrame] = {}

    @overload
    def get(self,*, key: IndexKey) -> pd.DataFrame:
        ...
    
    @overload
    def get(self, key: RegularKey,*, freq: Freq = 'quarterly', season: bool = False) -> pd.DataFrame:
        ...
    
    def get(self, key:GdpKey, freq: Freq = 'quarterly', season: bool = False) -> pd.DataFrame:
        """
        Данные по листу. 
        key: название показателя
        freq: 'quarterly' или 'annual'
        season: True, если нужны данные с исключением сезонного фактора
        """
        try:
            spec = _SHEETS[(key, season)]
        except KeyError:
            raise KeyError(f"Нет данных с ключом {key!r} и сезонностью season={season}")

        if spec.can_aggregate == False:
            freq = 'quarterly'
        cache_key = (key, freq, season)

        if cache_key not in self._get_cache:
            df_quarterly = quarterly(self.sheets[spec.name].copy())

            if key.startswith('index_'):
                df_quarterly = df_quarterly.rename(columns={'ВВП': 'Индекс физ. объема'})

            if key.startswith('deflator_'):
                df_quarterly = df_quarterly.rename(columns={'ВВП': 'Индексы дефлятора ВВП'})
            
            if freq == "annual":
                result =  annual(df_quarterly)
            else:
                result = df_quarterly 
            self._get_cache[cache_key] = result
        return self._get_cache[cache_key]
        

    def available_sheets(self) -> pd.DataFrame:
        """Возвращает таблицу со списком всех доступных данных."""
        data = []
        for (key, season), spec in _SHEETS.items():
            data.append({
                "Ключ (key)": key,
                "Сезонность (season)": season,
                "Лист": spec.name,
                "Описание": spec.doc
            })
        return pd.DataFrame(data)    

if __name__ == "__main__":
    gdp = GDP()
    print(gdp.get(key='gdp_2011_now',freq='annual'))
    print(gdp.get(key='gdp_2011_2016_2011p',freq='quarterly',season=True))
