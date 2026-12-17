"""抓完資料後的共同處理:補欄位角色、加品牌。所有轉接器的結果都走這裡。"""
from analysis.enrich import add_brand
from analysis.profile import infer_roles, is_product_table, read_csv_bytes
from core.schema import CATEGORY, NAME, ScrapeResult


def finalize(res):
    for name, df in list(res.tables.items()):
        if res.view != "table":
            continue
        roles = dict(res.roles.get(name) or infer_roles(df))
        name_col = next((c for c, r in roles.items() if r == NAME), None)
        if name_col and (res.meta.get("brand") or is_product_table(df, roles)):
            df = add_brand(df, name_col)
            roles["品牌"] = CATEGORY
        res.tables[name] = df
        res.roles[name] = roles
    if not res.primary and res.tables:
        res.primary = next(iter(res.tables))
    return res


def result_from_csv(raw, filename):
    df = read_csv_bytes(raw)
    res = ScrapeResult(label="上傳的 CSV", title=filename, tables={"資料": df}, primary="資料",
                       meta={"source": "上傳的 CSV", "keyword": "", "url": filename, "slug": "upload"})
    return finalize(res)
