import pandas as pd


class RosstatFrame(pd.DataFrame):
    """DataFrame с человеческой выгрузкой: знает, как назвать колонки в файле."""
    @property
    def _constructor (self):
        return RosstatFrame
    def to_excel(self, path: str, **kwargs) -> None:  # type: ignore
        rename_map = self.attrs.get("rename", {})
        pd.DataFrame(self).rename(columns=rename_map).to_excel(path,index=False,**kwargs)