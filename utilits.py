import re

import pandas as pd


def classify_column(series: pd.Series) -> str:
    """Определяет роль столбца по содержимому: 'year' | 'quarter' | 'value' | 'other'."""
    s = series.dropna().astype(str).str.strip()
    s = s[s != ""]                      # убираем пустые ячейки
    if s.empty:
        return "other"
    # 1. ГОД: 
    # ^\d{4} — ровно 4 цифры в начале
    # (?!\d) — сразу после них НЕ может быть цифры (защита от 420394...)
    # (\.0)? — опционально .0 (из-за float в Excel)
    # (\s*\(?\d{1,2}\)?)* — опционально сноски: пробелы, скобки, 1-2 цифры (1), (1), 12))
    # \D*\$ — в конце только нецифры
    year_re = s.str.match(r"^\d{4}(?!\d)(\.0)?(\s*\(?\d{1,2}\)?)*\D*$", na=False)

    # кто выдрачивал регулярки до нейронок, ВЫ ПРОСТО ЗВЕРИ МОЕ УВАЖЕНИЕ,  Я ТУТ С НАВЫКОМ В 7 МЕСЯЦЕВ)
    footnote_merged = s.str.match(r"^\d{4}\d{1,2}\)\D*$", na=False)
    year_re = year_re | footnote_merged
    # квартал: римская цифра + слово "квартал" в любом регистре, с любым мусором
    quarter_re = s.str.contains(r"[IVX]+\s*квартал", case=False, regex=True)

    # число: цифры, возможно запятая/точка как десятичный разделитель, пробелы-разряды
    num_re = s.str.replace(" ", "", regex=False).str.replace(',','.')\
     .str.match(r"^-?\d+(\.\d+)?$", flags=re.IGNORECASE,na=False)
    if year_re.mean() > 0.7:
        return "year"
    if quarter_re.mean() > 0.7:
        return "quarter"
    if num_re.mean() > 0.7:
        return "value"
    return "other"

def auto_columns(df: pd.DataFrame, name: str | None=None) -> pd.DataFrame:
    """Оставляет один столбец-год, один квартал и первый числовой; остальное отсекает."""
    df = df.T.reset_index()
    roles = {col: classify_column(df[col]) for col in df.columns}
    year_col = next((c for c, r in roles.items() if r == "year"), None)
    quarter_col = next((c for c, r in roles.items() if r == "quarter"), None)
    value_col = next((c for c, r in roles.items() if r == "value"), None)
    if quarter_col is None:
        df = df[[year_col,value_col]].copy()
        df.columns = ['Год',name]
        df["Год"] = df["Год"].astype(str).str.extract(r"(\d{4})")[0] 
    else:
        df = df[[year_col, quarter_col, value_col]].copy()
        df.columns = ["Год", "Квартал", name]
        df["Год"] = df["Год"].astype(str).str.extract(r"(\d{4})")[0] 
        df["Год"] = df["Год"].ffill()
    df = df.dropna().reset_index(drop=True)
    df['Год'] = df['Год'].astype(int)
    df[name] = df[name].astype(float)
    return df

def annual(df, name) -> pd.DataFrame:
    df = df.groupby("Год", as_index=False)[name].sum().copy()
    return df

class RosstatFrame(pd.DataFrame):
    """DataFrame с человеческой выгрузкой: знает, как назвать колонки в файле."""
    @property
    def _constructor (self):
        return RosstatFrame
    def to_excel(self, path: str, **kwargs) -> None:  # type: ignore
        rename_map = self.attrs.get("rename", {})
        pd.DataFrame(self).rename(columns=rename_map).to_excel(path,index=False,**kwargs)