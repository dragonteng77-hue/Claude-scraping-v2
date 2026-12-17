"""轉接器基底:一個網站一個轉接器。新增網站 = 新增一個檔 + 放進 scrapers/__init__.py 的清單。"""


class Adapter:
    key = ""
    label = ""
    status = "ready"            # ready | unverified(尚未在真實網站驗證)

    def match(self, url):
        """網址屬於這個網站就回傳 dict(可放解析出的資訊),否則回傳 None。"""
        raise NotImplementedError

    def inputs(self, site):
        """回傳 list[InputSpec]。"""
        return []

    def fetch(self, site, values):
        """回傳 ScrapeResult;失敗請丟 RuntimeError(訊息要讓使用者知道下一步)。"""
        raise NotImplementedError
