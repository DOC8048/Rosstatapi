import re  # noqa: N999
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from xml.etree import ElementTree as ET

import pandas as pd
import requests

from ..core.frame import RosstatFrame
from ..core.sourse import RosstatWorkbook


@dataclass(frozen=True)
class CpiColumn:
    col: int      # индекс колонки в месячном листе
    key: str      # короткое имя в коде
    doc: str      # человеческое имя для Excel

_COLUMNS: tuple[CpiColumn, ...] = (
    CpiColumn(2, 'cpi_total',    'ИПЦ, % к пред. месяцу'),
    CpiColumn(3, 'cpi_food',     'продовольственные товары, % к пред. месяцу'),
    CpiColumn(4, 'cpi_nonfood',  'непродовольственные товары, % к пред. месяцу'),
    CpiColumn(5, 'cpi_services', 'услуги, % к пред. месяцу'),
)
Freq = Literal[
    'cpi_monthly',
    'cpi_annual',
    'rus_monthly',
    'rus_annual',
    'cpi_cbr'
]

_SHEET_RE = re.compile(r'(\d{2})\((\d{4})\)')

class CPI(RosstatWorkbook):
    URL = "https://rosstat.gov.ru/storage/mediabank/ipc_RF_fo_sub_10-2026.xlsx"  # актуальный адрес уточни на сайте

    def __init__(self, url: str | None = None):
        super().__init__(url)
        # 1. Создаем пустой словарь для кеша при создании объекта
        self._get_cache: pd.DataFrame | None=None
    def _long(self) -> pd.DataFrame:
        """Все месячные листы в одну длинную таблицу. Название территории — по коду, самое свежее."""
        if self._get_cache is None:
            frames, names = [], {}
            for sheet_name, raw in self.sheets.items():
                m = _SHEET_RE.fullmatch(sheet_name)
                if not m:
                    continue  # лист «Содержание» и нестандартные листы пропускаем
                month, year = int(m.group(1)), int(m.group(2))
                df = raw.iloc[:, [0, 1, *[c.col for c in _COLUMNS]]]
                df = df.dropna()
                df.columns = ['Код', 'Территория', *(c.key for c in _COLUMNS)]
                df['Год'], df['Месяц'] = year, month
                frames.append(df)
                # последнее имя в файле считаем актуальным
                for code, terr in zip(df['Код'], df['Территория']):
                    names[code] = str(terr).replace('\n', ' ').strip()
            long_df = pd.concat(frames, ignore_index=True)
            long_df['Территория'] = long_df['Код'].map(names)
            value_cols = [c.key for c in _COLUMNS]
            long_df[value_cols] = long_df[value_cols].astype(float)
            self._get_cache = long_df
        return self._get_cache

    def get(self, key: Freq = 'cpi_monthly') -> pd.DataFrame:
        df = self._long()
        if key == 'cpi_monthly':
            result = df
        elif key == 'rus_monthly':
            result = df[df['Территория'] == 'Российская Федерация']
        elif key == 'cpi_annual':
            result = self._annual(self._long())
        elif key == 'rus_annual':
            rus_df = df[df['Территория'] == 'Российская Федерация']
            result = self._annual(rus_df)
        elif key == 'cpi_cbr':
            result = self.get_inflation()
        else:
            raise KeyError(f"Нет данных с ключом {key!r}")
        frame = RosstatFrame(result)
        frame.attrs['rename'] = {c.key: c.doc for c in _COLUMNS}
        return frame
    @staticmethod
    def _annual(long_df: pd.DataFrame) -> pd.DataFrame:
        """Консолидация за год: произведение 12 месячных индексов = декабрь к декабрю предыдущего года."""
        value_cols = [c.key for c in _COLUMNS]
        norm = long_df.copy()
        norm[value_cols] = norm[value_cols] / 100          # 100.99 -> 1.0099
        ann = norm.groupby(['Код', 'Территория', 'Год'])[value_cols].prod() * 100
        ann = ann.round(2).astype(float)                                  # 111.92 -> 111.92% к декабрю пред. года
        months = long_df.groupby(['Код', 'Год'])['Месяц'].max()
        ann['Месяцев в году'] = months.values                # 2026 пока неполный год
        return ann.reset_index()


    @staticmethod
    def get_inflation(start_date='2013-01-01', end_date=None):
        """
        Получает данные по инфляции (индекс потребительских цен) с сайта ЦБ РФ через SOAP.
        Возвращает pandas DataFreme из дат и значениями инфляции (в процентах).
        """
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        url = "https://www.cbr.ru/secinfo/secinfo.asmx"
        headers = {
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": "http://web.cbr.ru/InflationXML",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
        
        body = f'''<?xml version="1.0" encoding="utf-8"?>
        <soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                    xmlns:xsd="http://www.w3.org/2001/XMLSchema"
                    xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
        <soap:Body>
            <InflationXML xmlns="http://web.cbr.ru/">
            <DateFrom>{start_date}</DateFrom>
            <DateTo>{end_date}</DateTo>
            </InflationXML>
        </soap:Body>
        </soap:Envelope>'''
        
        response = requests.post(url, data=body, headers=headers,timeout=30)
        
        if response.status_code != 200:
            raise Exception(f"Ошибка HTTP: {response.status_code}")  # noqa: TRY002
        
        root = ET.fromstring(response.content)
        
        # Данные лежат в тегах <RI>
        data = []
        for item in root.findall('.//RI'):
            dts_elem = item.find('DTS')
            inf_elem = item.find('infVal')
            target_elem = item.find('AimVal')
            if dts_elem is not None and inf_elem is not None and target_elem is not None:
                # Дата в формате MM.YYYY, превратим в datetime (первый день месяца)
                assert dts_elem.text is not None
                month, year = dts_elem.text.split('.')
                date_str = f"{year}-{month}-01"
                date = pd.to_datetime(date_str)
                assert inf_elem.text is not None
                inf_val = float(inf_elem.text.replace(',','.'))
                data.append({'date': date, 'inflation': inf_val})
        
        # Если не нашли, попробуем с пространством имён (на случай, если потребуется)
        if not data:
            ns = {'cbr': 'http://web.cbr.ru/'}
            for item in root.findall('.//cbr:RI', ns):
                dts_elem = item.find('cbr:DTS', ns)
                inf_elem = item.find('cbr:infVal', ns)
                target_elem = item.find('cbr:AimVal', ns)
                if dts_elem is not None and inf_elem is not None and target_elem is not None:
                    assert dts_elem.text is not None
                    month, year = dts_elem.text.split('.')
                    date_str = f"{year}-{month}-01"
                    date = pd.to_datetime(date_str)
                    assert inf_elem.text is not None
                    inf_val = float(inf_elem.text.replace(',','.'))
                    data.append({'date': date, 'inflation': inf_val})
        
        if not data:
            raise ValueError("Не удалось извлечь данные из ответа.")
        
        df = pd.DataFrame(data)
        df = df.sort_values('date').reset_index(drop=True)
        return df
       

