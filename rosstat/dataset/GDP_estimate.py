from dataclasses import dataclass  # noqa: N999
from functools import cached_property
from typing import Literal

import pandas as pd

from ..core.frame import RosstatFrame
from ..core.parsers import auto_columns
from ..core.sourse import RosstatWorkbook


@dataclass(frozen=True)
class SheetSpec:
    index: int
    doc: str
    can_aggregate: bool = True

_SHEETS_pps = {
    'gdp_pps':                 SheetSpec(1, 'ВВП России по паритету покупательной способности (в текущих ценах, млрд долл. США)'),
    'gdp_world_share':         SheetSpec(2, 'Доля России в мировом ВВП (оценка), в процентах, Мир = 100'),
    'gdp_pps_per_capita':      SheetSpec(3, 'ВВП России на душу населения по паритету покупательной способности (в текущих ценах, долл. США)'),
    'gni_pps_per_capita':      SheetSpec(4, 'Валовой национальный доход на душу населения по паритету покупательной способности (в текущих ценах, долл. США)'),
    'hh_consumption_pps_per_capita': SheetSpec(5, 'Фактическое конечное потребление домашних хозяйств на душу населения по паритету покупательной способности (в текущих ценах, долл. США)'),
    'hh_expenditure_pps_per_capita': SheetSpec(6, 'Расходы на конечное потребление домашних хозяйств на душу населения по паритету покупательной способности (в текущих ценах, долл. США)'),
    'ppp':                     SheetSpec(7, 'Паритет покупательной способности (российских рублей за 1 доллар США)'),
}

PPSKey = Literal[
    'gdp_pps',
    'gdp_world_share',
    'gdp_pps_per_capita',
    'gni_pps_per_capita',
    'hh_consumption_pps_per_capita',
    'hh_expenditure_pps_per_capita',
    'ppp',
]


class GDP_PPS(RosstatWorkbook):
    URL = r'https://rosstat.gov.ru/storage/mediabank/Ocenka_VVP_06072026.xlsx'

    def __init__(self, url: str | None = None):
        super().__init__(url)
        self._get_cache: dict[str, pd.DataFrame] = {}

    @cached_property
    def _index_sheets(self) -> dict[int, pd.DataFrame]:
        '''Переименовываем под индекс'''
        return {i: df for i, df in enumerate(self.sheets.values())}

    def get(self, key: PPSKey):
        try:
            spec = _SHEETS_pps[key]
        except KeyError:
            raise KeyError(f"Нет данных с ключом {key!r}")
        cache_key = key
        if cache_key not in self._get_cache:
            df = auto_columns(df=self._index_sheets[spec.index].copy(), name=key)
            frame = RosstatFrame(df)
            self._get_cache[cache_key] = frame
            frame.attrs['rename'] = {key: spec.doc}
        return self._get_cache[cache_key]

    def available_sheets(self) -> pd.DataFrame:
        """Возвращает таблицу со списком всех доступных данных."""
        data = []
        for key, spec in _SHEETS_pps.items():
            data.append({
                "Ключ (key)": key,
                "Лист": spec.index,
                "Описание": spec.doc,
            })
        return pd.DataFrame(data)
