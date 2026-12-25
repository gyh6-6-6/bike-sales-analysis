# 自行车销售订单分析 · MySQL + Python 自动化报表

把「Power Query 手工清洗 → Power Pivot 建模 → Power BI 看板」这套 BI 流程，用代码重做一遍：
**pandas 清洗原始 Excel → 写入 MySQL 4 张表 → SQL 计算指标 → Matplotlib / openpyxl 自动出图与月报**，一条命令可重跑。

数据为 2018 年某自行车品牌销售订单（订单明细、销售架构、销售目标、时间表 4 个 Sheet，原始 64,080 行）。

## 分析结论（2018 年全年）

| 指标 | 结果 |
|---|---|
| 有效订单 | 3,915 笔（原始 64,080 行中 60,165 行为纯空行，已剔除） |
| 销售额 / 销量 | ¥7,896,482.84 / 5,694 件 |
| 年度目标 / 达成率 | ¥7,836,246 / **100.8%** |
| 客户 / 产品 / 省份 | 3,162 家 / 23 种 / 31 个 |
| 销售额 TOP1 品类 | 公路自行车 2,442 单，占销售额 67.4% |
| 销售额 TOP2 品类 | 山地自行车 891 单，占销售额 30.0%（前二合计 85.1%） |
| 客户复购 | 复购客户 373 家，复购率 11.8%，贡献销售额 18.4% |
| 区域分布 | TOP5 为海南、河北、安徽、上海、广东，单省占比 3.6%–3.8%，高度分散 |
| 月度节奏 | 1 月最高 ¥91.6 万，8 月最低 ¥44.6 万 |

## 图表预览

![月度销售与目标达成率](docs/img/monthly_target.png)

![省份销售额 TOP5](docs/img/province_top5.png)

![产品销售结构](docs/img/product_mix.png)

完整产物见 output

## 目录结构

```
.
├─ data/订单数据.xlsx          原始数据（4 个 Sheet）
├─ sql/01_schema.sql           建库 + 4 张表（orders / sales_org / sales_target / calendar）
├─ sql/02_metrics.sql          6 条指标 SQL（Q1–Q6），按 `-- >>> 编号 名称` 分块
├─ etl/config.py               数据库连接与路径配置（可用环境变量覆盖）
├─ etl/01_load.py              清洗 + 入库，支持 --dry-run 空跑校验
├─ etl/02_report.py            读取 SQL 结果 → 3 张图 + 多 Sheet Excel 月报
├─ docs/img/                   README 用的图
└─ output/                     运行产物
```

## 快速开始

```bash
# 1) 安装依赖（Python 3.10+，MySQL 8）
pip install -r requirements.txt

# 2) 建库建表
mysql -uroot -p < sql/01_schema.sql

# 3) 配置数据库连接（三选一）：改 etl/config.py，或设环境变量
export MYSQL_USER=root MYSQL_PASSWORD=你的密码 MYSQL_HOST=127.0.0.1 MYSQL_PORT=3306

# 4) 清洗 + 入库：先空跑看清洗结果，再正式写库
python etl/01_load.py --dry-run
python etl/01_load.py

# 5) 生成图表与 Excel 月报（脚本会逐条执行 02_metrics.sql 并导出）
python etl/02_report.py
```

## 指标口径

| 编号 | 指标 | 口径与用到的 SQL |
|---|---|---|
| Q1 | 月度销售与目标达成率 | 订单按 `order_month` 汇总 ÷ `sales_target` 按月汇总（2018 年，14 人 × 12 月 = 168 条目标）；`JOIN` + `GROUP BY` |
| Q2 | 省份销售额 TOP5 | 按省份汇总销售额与订单数，占比分母为全表销售额（标量子查询）；`ORDER BY ... LIMIT 5` |
| Q3 | 产品销售结构 | 按产品汇总订单数、销量、销售额与占比；`GROUP BY` + 标量子查询 |
| Q4 | 销售代表业绩排名 | 订单 `JOIN` 销售架构（14 名代表 → 4 位经理）与年度目标，计算年度达成率并用 `RANK() OVER (ORDER BY ...)` 排名 |
| Q5 | 客户复购情况 | 先按 `customer_id` 聚合出下单次数，再统计下单 ≥ 2 次的客户数与人数占比、销售额占比（注意用 `* 100.0` 避免整数除法） |
| Q6 | 季度销售达成 | 订单与目标都只到月份，先 `JOIN calendar` 映射到季度；目标额在子查询里按季度汇总后再与订单关联（否则 168 条明细目标会把销售额放大）；`GROUP BY` 季度 |

## 表结构

| 表 | 粒度 | 主键 | 说明 |
|---|---|---|---|
| `orders` | 一行一笔订单 | `order_id` | 清洗后的订单明细（事实表），含派生列 `order_year` / `order_month`；建 `order_date`、`province`、`sales_id`、`product_id` 索引 |
| `sales_org` | 一名销售代表 | `sales_id` | 销售代表 → 销售经理 |
| `sales_target` | 一人一月 | `(sales_id, target_year, target_month)` | 月度业绩目标，2018 年共 168 条 |
| `calendar` | 一年一月 | `(cal_year, cal_month)` | 时间维度（年 / 月 / 季度） |

## 数据清洗要点

1. **60,165 行空行**：原表 64,080 行里只有 3,915 行有订单编号，其余是只剩格式的空行，不删会让所有 `COUNT(*)` 翻 16 倍；口径为「订单编号非空」。
2. **省份字段带空格**：源数据是 `  广 东    ` 这类写法（前后空格 + 字间空格），不去掉会在 `GROUP BY` 时拆成几十个重复维度值；清洗后归并为 31 个标准省份名。
3. **日期拆分**：把 `下单日期` 转成日期类型后派生年 / 月两列，供 SQL 按月、按季度聚合；`时间表`里的 `2018年`、`1月`、`第一季度` 也解析成整数列。
4. **类型对齐**：客户 ID、销售代表 ID、产品 ID 在源表是数值型，统一转文本，避免与维度表关联时出现隐式转换或漏关联；数量 / 单价 / 金额转数值。
5. **幂等重跑**：`01_load.py` 入库前会重建数据，脚本重复执行结果一致。

以上动作最初在 Excel 的 **Power Query** 编辑器中完成；`output/销售分析月报.xlsx` 最后一个 Sheet「PowerQuery清洗步骤」记录了对应的 11 步操作、M 函数与参考 M 代码，pandas 脚本按同一套规则复现。

## Roadmap

- [x] `Q6 季度销售达成`：按季度汇总销售额与目标额（把 `target_month` 映射到季度后再汇总）
- [ ] `01_load.py --check`：入库后自动校验行数与金额合计，对不上即报错退出
- [ ] 调度化：用 Airflow / Windows 任务计划每月自动重跑并归档月报
