"""已啟用的轉接器清單。要停用某個網站,從 ADAPTERS 拿掉;要新增網站,加一個檔再放進來。
順序有意義:通用的(開放資料 CSV)放最後。"""
from scrapers.momo import Momo
from scrapers.opendata_csv import OpenDataCSV
from scrapers.pchome import PChome
from scrapers.wikipedia import Wikipedia

ADAPTERS = [PChome(), Momo(), Wikipedia(), OpenDataCSV()]
ADAPTER_MAP = {a.key: a for a in ADAPTERS}
