# -*- coding: utf-8 -*-
"""
第 ② 步：从 MySQL 读指标查询的结果 → 生成 3 张图 + 1 个多 Sheet Excel 月报

运行：  python etl\02_report.py
前置：  已执行 sql\01_schema.sql 和 sql\02_metrics.sql 对应步骤（01_load.py 已入库）

产物（都在 output 目录）：
  图表_月度目标达成.png / 图表_省份TOP5.png / 图表_产品结构.png
  销售分析月报.xlsx（Sheet 与 02_metrics.sql 里的 Q1-Q6 一一对应）
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import DB_URL, METRICS_SQL, OUTPUT_DIR  # noqa: E402


def load_queries(sql_path: Path) -> dict:
    """按 `-- >>> 标题` 把 02_metrics.sql 切成 {标题: SQL}。"""
    blocks, cur = {}, None
    for line in sql_path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("-- >>>"):
            cur = line.split(">>>", 1)[1].strip()
            blocks[cur] = []
        elif cur is not None:
            blocks[cur].append(line)
    result = {}
    for name, lines in blocks.items():
        sql = "\n".join(lines).strip()
        # 只有注释的块（还没写的改造题）跳过
        if any(l.strip() and not l.strip().startswith("--") for l in sql.splitlines()):
            result[name] = sql
    return result


def has_chinese() -> None:
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    matplotlib.rcParams["axes.unicode_minus"] = False


def chart_monthly(df: pd.DataFrame, out: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    ax.bar(df["月份"], df["销售额"], color="#2b6cb0", width=0.62, label="销售额")
    ax.plot(df["月份"], df["目标额"], color="#e07b39", marker="o", linewidth=1.6, label="目标额")
    for x, y, r in zip(df["月份"], df["销售额"], df["达成率%"]):
        ax.text(x, y, f"{r:.0f}%", ha="center", va="bottom", fontsize=7, color="#1f2937")
    ax.set_title("2018 年各月销售额 vs 目标额（柱顶为达成率）", fontsize=11)
    ax.set_xlabel("月份")
    ax.set_ylabel("金额 / 元")
    ax.set_xticks(df["月份"])
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def chart_province(df: pd.DataFrame, out: Path) -> None:
    import matplotlib.pyplot as plt

    d = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 3.4), dpi=150)
    ax.barh(d["省份"], d["销售额"], color="#3182ce")
    for i, (v, p) in enumerate(zip(d["销售额"], d["销售额占比%"])):
        ax.text(v, i, f"  {v/10000:.1f} 万（{p:.1f}%）", va="center", fontsize=8)
    ax.set_title("省份销售额 TOP5", fontsize=11)
    ax.set_xlabel("销售额 / 元")
    ax.set_xlim(0, df["销售额"].max() * 1.30)
    ax.grid(axis="x", linestyle=":", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def chart_product(df: pd.DataFrame, out: Path) -> None:
    import matplotlib.pyplot as plt

    topn = 8
    d = df.head(topn).iloc[::-1]
    rest = df.iloc[topn:]
    if len(rest):
        d = pd.concat([pd.DataFrame([{"产品": f"其他（{len(rest)} 种）",
                                      "销售额": rest["销售额"].sum()}]), d], ignore_index=True)
    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    ax.barh(d["产品"], d["销售额"], color="#38a169")
    for i, v in enumerate(d["销售额"]):
        ax.text(v, i, f"  {v/10000:.1f} 万", va="center", fontsize=8)
    ax.set_title("产品销售结构（按销售额，TOP8 + 其他）", fontsize=11)
    ax.set_xlabel("销售额 / 元")
    ax.set_xlim(0, d["销售额"].max() * 1.22)
    ax.grid(axis="x", linestyle=":", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main() -> None:
    from sqlalchemy import create_engine, text

    has_chinese()
    OUTPUT_DIR.mkdir(exist_ok=True)
    engine = create_engine(DB_URL, pool_pre_ping=True)
    queries = load_queries(METRICS_SQL)

    results = {}
    with engine.connect() as conn:
        for name, sql in queries.items():
            df = pd.read_sql(text(sql), conn)
            results[name] = df
            print(f"\n--- {name} ---")
            print(df.to_string(index=False))

    # Excel 多 Sheet
    xlsx = OUTPUT_DIR / "销售分析月报.xlsx"
    sheet_names = {"Q1": "月度达成", "Q2": "省份TOP5", "Q3": "产品结构",
                   "Q4": "销售代表排名", "Q5": "客户复购", "Q6": "季度达成"}
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        for name, df in results.items():
            sheet = sheet_names.get(name[:2], name[:28])
            df.to_excel(writer, sheet_name=sheet, index=False)
    print(f"\n已导出：{xlsx}")

    # 三张图（对应 Q1 / Q2 / Q3）
    for name, df in results.items():
        if name.startswith("Q1"):
            chart_monthly(df, OUTPUT_DIR / "图表_月度目标达成.png")
        elif name.startswith("Q2"):
            chart_province(df, OUTPUT_DIR / "图表_省份TOP5.png")
        elif name.startswith("Q3"):
            chart_product(df, OUTPUT_DIR / "图表_产品结构.png")
    print(f"已导出 3 张图到：{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
