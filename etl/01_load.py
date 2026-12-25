# -*- coding: utf-8 -*-
"""
第 ① 步：Excel 原始数据 → 清洗 → 写入 MySQL

运行：  python etl\01_load.py            （会写库）
        python etl\01_load.py --dry-run  （只清洗、只打印，不连数据库，用来先验证结果）

清洗规则（对应你 Power Query 里做过的动作，这里用代码再做一遍）：
  1) 删掉「订单编号」为空的行（原表 64,080 行里 60,165 行是纯空行）
  2) 「客户省份」去掉所有空格（源数据里有 "  广 东    " 这种写法）
  3) 「下单日期」转成日期，并派生「年份」「月份」两列
  4) 客户ID / 销售代表ID / 产品ID / 销售代表ID 统一转成文本
  5) 数量、单价、金额转成数值
  6) 销售目标表、时间表里的 "2018年"、"1月"、"第一季度" 解析成整数列
"""
import re
import sys
from pathlib import Path

import pandas as pd

# 允许在任意目录下直接运行本文件
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_URL, RAW_XLSX  # noqa: E402

SHEET_ORDERS = "订单信息表"
SHEET_ORG = "销售架构表"
SHEET_TARGET = "销售目标表"
SHEET_CAL = "时间表"


def to_text_id(s: pd.Series) -> pd.Series:
    """把 ID 列统一成去空格的文本：29955 / '29955' / '29955.0' → '29955'。"""
    return (
        s.astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.replace(r"\s+", "", regex=True)
    )


def clean_orders(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df = df[df["订单编号"].notna()]                     # 1) 删空行
    df["订单编号"] = df["订单编号"].astype(str).str.strip()

    for col in ["客户ID", "销售代表ID", "产品ID"]:       # 4) ID 转文本
        df[col] = to_text_id(df[col])

    df["客户省份"] = (                                   # 2) 省份去空格
        df["客户省份"].astype(str).str.replace(r"\s+", "", regex=True)
    )

    df["下单日期"] = pd.to_datetime(df["下单日期"])       # 3) 日期 + 年/月
    df["年份"] = df["下单日期"].dt.year.astype("int64")
    df["月份"] = df["下单日期"].dt.month.astype("int64")

    for col in ["数量", "单价", "金额"]:                  # 5) 数值
        df[col] = pd.to_numeric(df[col])
    df["数量"] = df["数量"].astype("int64")

    df = df.rename(columns={
        "订单编号": "order_id", "客户ID": "customer_id", "客户名称": "customer_name",
        "客户省份": "province", "销售代表ID": "sales_id", "下单日期": "order_date",
        "年份": "order_year", "月份": "order_month", "产品ID": "product_id",
        "产品名称": "product_name", "数量": "qty", "单价": "price", "金额": "amount",
    })
    cols = ["order_id", "customer_id", "customer_name", "province", "sales_id",
            "order_date", "order_year", "order_month", "product_id",
            "product_name", "qty", "price", "amount"]
    return df[cols].reset_index(drop=True)


def clean_org(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["销售ID"] = to_text_id(df["销售ID"])
    df = df[df["销售ID"].notna()]
    return df.rename(columns={"销售ID": "sales_id", "销售代表": "sales_name",
                              "销售经理": "manager_name"})[["sales_id", "sales_name", "manager_name"]]


def clean_target(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["销售代表ID"] = to_text_id(df["销售代表ID"])
    df["年份"] = df["年份"].astype(str).str.extract(r"(\d+)").astype(int)
    df["月份"] = df["月份"].astype(str).str.extract(r"(\d+)").astype(int)
    df["业绩目标"] = pd.to_numeric(df["业绩目标"])
    return df.rename(columns={"销售代表ID": "sales_id", "销售姓名": "sales_name",
                              "年份": "target_year", "月份": "target_month",
                              "业绩目标": "target_amount"})[
        ["sales_id", "sales_name", "target_year", "target_month", "target_amount"]]


def clean_calendar(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["年份"] = df["年份"].astype(str).str.extract(r"(\d+)").astype(int)
    df["月份"] = df["月份"].astype(str).str.extract(r"(\d+)").astype(int)
    quarter_map = {"第一季度": 1, "第二季度": 2, "第三季度": 3, "第四季度": 4}
    df["季度"] = df["季度"].astype(str).str.strip().map(quarter_map)
    return df.rename(columns={"年份": "cal_year", "月份": "cal_month",
                              "季度": "quarter"})[["cal_year", "cal_month", "quarter"]]


def build_tables() -> dict:
    xls = pd.read_excel(RAW_XLSX, sheet_name=None)
    tables = {
        "orders": clean_orders(xls[SHEET_ORDERS]),
        "sales_org": clean_org(xls[SHEET_ORG]),
        "sales_target": clean_target(xls[SHEET_TARGET]),
        "calendar": clean_calendar(xls[SHEET_CAL]),
    }
    return tables


def print_summary(tables: dict) -> None:
    o, org, tgt, cal = (tables["orders"], tables["sales_org"],
                        tables["sales_target"], tables["calendar"])
    print("=" * 56)
    print("清洗结果（这些数字＝简历里可以写的数字）")
    print("=" * 56)
    print(f"orders        有效订单 {len(o):,} 笔    原始表 64,080 行 → 删除空行 {64080 - len(o):,} 行")
    print(f"              销售额合计 ¥{o['amount'].sum():,.2f}   销量 {int(o['qty'].sum()):,} 件")
    print(f"              覆盖省份 {o['province'].nunique()} 个   产品 {o['product_name'].nunique()} 种   客户 {o['customer_id'].nunique():,} 家")
    print(f"              日期范围 {o['order_date'].min():%Y-%m-%d} ~ {o['order_date'].max():%Y-%m-%d}")
    print(f"sales_org     销售代表 {len(org)} 人   销售经理 {org['manager_name'].nunique()} 人")
    print(f"sales_target  月度目标 {len(tgt)} 条   目标合计 ¥{tgt['target_amount'].sum():,.2f}")
    print(f"calendar      {len(cal)} 个月")

    # 自检：任一条不通过说明清洗逻辑有问题，先别写库
    assert len(o) == 3915, f"有效订单数不对：{len(o)}"
    assert round(o["amount"].sum(), 2) == 7896482.84, f"销售额合计不对：{o['amount'].sum()}"
    assert o["province"].nunique() == 31, "省份数不对（去空格没生效？）"
    assert len(tgt) == 168, f"目标条数不对：{len(tgt)}"
    assert round(tgt["target_amount"].sum(), 2) == 7836246.0, f"目标合计不对：{tgt['target_amount'].sum()}"
    print("\n自检通过：行数 / 销售额 / 省份数 / 目标条数 全部与源表一致")


def write_db(tables: dict) -> None:
    from sqlalchemy import create_engine, text

    engine = create_engine(DB_URL, pool_pre_ping=True)
    with engine.begin() as conn:
        for name, df in tables.items():
            conn.execute(text(f"DELETE FROM {name}"))     # 先清空，保证可以反复重跑
            df.to_sql(name, conn, if_exists="append", index=False, chunksize=1000)
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            print(f"写入 {name:<12} 表：{cnt:>6,} 行")


def main() -> None:
    tables = build_tables()
    print_summary(tables)
    if "--dry-run" in sys.argv:
        print("\n[dry-run] 只做了清洗和校验，没有写数据库")
        return
    write_db(tables)
    print("\n完成：下一步执行 sql\\02_metrics.sql 里的 5 条指标查询")


if __name__ == "__main__":
    main()
