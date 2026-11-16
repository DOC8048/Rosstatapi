
from functools import cached_property

import pandas as pd

from sourse import RosstatWorkbook
from utilits import annual, quarterly


class GDP(RosstatWorkbook):
    URL = "https://rosstat.gov.ru/storage/mediabank/VVP_kvartal_s-1995-2026.xlsx"
    
    def _get_quarterly(self, sheet_name: str) -> pd.DataFrame:
        """Берет лист, копирует и парсит."""
        df = self.sheets[sheet_name].copy()
        return quarterly(df)

    def _get_annual(self, sheet_name: str) -> pd.DataFrame:
        """Берет лист, парсит и делает годовую сумму."""
        df_q = self._get_quarterly(sheet_name)
        return annual(df_q) # type: ignore

    #Валовой внутренний продукт (в текущих ценах, млрд.руб., до 1998г. -трлн.руб.) 1995-2011гг.
   
    @cached_property
    def quarterly_1995_2011_gdp(self):
        return self._get_quarterly('1')

    @cached_property
    def annual_1995_2011_gdp(self):
        return self._get_annual('1')
    
    #Валовой внутренний продукт (в текущих ценах, млрд.руб.) 2011-2026гг.
    
    @cached_property
    def quarterly_2011_now_gdp(self):
        return self._get_quarterly('2')

    @cached_property
    def annual_2011_now_gdp(self):
        return self._get_annual('2')
    
    # Валовой внутренний продукт (в ценах 2008 г., млрд.руб.) 1995-2011гг.
    @cached_property
    def quarterly_1995_2011_gdp_price_2008(self):
        return self._get_quarterly('3')

    @cached_property
    def annual_1995_2011_gdp_price_2008(self):
        return self._get_annual('3')
    
    # Валовой внутренний продукт (в ценах 2008 г. с исключением сезонного фактора, млрд.руб.) 1995-2011гг.

    @cached_property
    def quarterly_1995_2011_gdp_price_2008_season(self):
        return self._get_quarterly('4')

    @cached_property
    def annual_1995_2011_gdp_price_2008_season(self):
        return self._get_annual('4')
    
    # Валовой внутренний продукт (в ценах 2011 г., млрд.руб.) 2011-2015гг.
    @cached_property
    def quarterly_2011_2015_gdp_price_2011(self):
        return self._get_quarterly('5')
    @cached_property
    def annual_2011_2015_gdp_price_2011(self):
        return self._get_annual('5')
    
    # Валовой внутренний продукт (в ценах 2011 г. с исключением сезонного фактора, млрд.руб.) 2011-2016гг.
    @cached_property
    def quarterly_2011_2016_gdp_price_2011_season(self):
        return self._get_quarterly('6')

    @cached_property
    def annual_2011_2016_gdp_price_2011_season(self):
        return self._get_annual('6')   
    
    #Валовой внутренний продукт (в ценах 2016 г., млрд.руб.) 2011-2022гг.
    @cached_property
    def quarterly_2011_2022_gdp_price_2016(self):
           return self._get_quarterly('7')
    @cached_property
    def annual_2011_2022_gdp_price_2016(self):
           return self._get_annual('7')
   
   #Валовой внутренний продукт (в ценах 2016 г. с исключением сезонного фактора, млрд.руб.) 2011-2022гг.
    @cached_property
    def quarterly_2011_2022_gdp_price_2016_season(self):
        return self._get_quarterly('8')

    @cached_property
    def annual_2011_2022_gdp_price_2016_season(self):
        return self._get_annual('8')       
    
    # Валовой внутренний продукт (в ценах 2021 г., млрд.руб.) 2011-2026гг.
    @cached_property
    def quarterly_2011_now_gdp_price_2021(self):
           return self._get_quarterly('9')
    @cached_property
    def annual_2011_now_gdp_price_2021(self):
           return self._get_annual('9')    
    # Валовой внутренний продукт (в ценах 2021 г. с исключением сезонного фактора, млрд.руб.) 2011-2026гг.
    @cached_property
    def quarterly_2011_now_gdp_price_2021_season(self):
        return self._get_quarterly('10')

    @cached_property
    def annual_2011_now_gdp_price_2021_season(self):
        return self._get_annual('10') 




