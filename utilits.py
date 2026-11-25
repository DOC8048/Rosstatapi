import re

import pandas as pd


def quarterly(df, name_gdp) -> pd.DataFrame: 
    df.columns = df.iloc[1]
    df = df.iloc[2:].T
    df.index.name = 'Год'
    df = df.reset_index()
    df = df.iloc[:,:3].copy()
    df.columns = ["Год", "Квартал", name_gdp]
    df["Год"] = df["Год"].astype(str).str.extract(r"(\d{4})")[0] 
    df["Год"] = df["Год"].ffill().astype(int)
    df[name_gdp] = df[name_gdp].astype(float)
    df['Квартал'] = df['Квартал'].str.extract(r'([IVX]+\s+квартал)', flags=re.IGNORECASE, expand=False)
    return df

def annual(df, name_gdp) -> pd.DataFrame:
    df = df.groupby("Год", as_index=False)[name_gdp].sum()
    return df