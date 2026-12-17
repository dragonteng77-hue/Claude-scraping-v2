"""標準資料格式:所有轉接器都回傳 ScrapeResult,畫面與分析層只認這個格式。"""
from dataclasses import dataclass, field

# 欄位角色
NAME, VALUE, URL, RATING, CATEGORY = "name", "value", "url", "rating", "category"


@dataclass
class InputSpec:
    """轉接器宣告自己需要的輸入,畫面依此自動長出輸入欄。"""
    key: str
    label: str
    kind: str = "text"          # text | int | checkbox
    default: object = ""
    help: str = ""
    placeholder: str = ""
    note: str = ""
    min: int = 1
    max: int = 5


@dataclass
class ScrapeResult:
    label: str                  # 例如 PChome 24h
    title: str                  # 例如 筆電
    tables: dict                # 表格名稱 -> DataFrame
    primary: str = ""           # 主要表格名稱
    view: str = "table"         # table | wikipedia
    roles: dict = field(default_factory=dict)   # 表格名稱 -> {欄位: 角色}
    meta: dict = field(default_factory=dict)    # source / keyword / url / fetched_at / brand
    notes: list = field(default_factory=list)  # 要顯示給使用者的提醒
