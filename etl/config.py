# -*- coding: utf-8 -*-
"""集中配置：数据库连接与项目路径。

安全约定：数据库密码只从环境变量读取，**不要把真实密码写进本文件**，
因为本仓库是公开的。运行前在终端设置：
    PowerShell:  $env:MYSQL_PASSWORD = "你的密码"
    Git Bash:    export MYSQL_PASSWORD="你的密码"
可选环境变量：MYSQL_HOST（默认 127.0.0.1）、MYSQL_PORT（默认 3306）、
              MYSQL_USER（默认 root）、MYSQL_DB（默认 bike_sales）
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_XLSX = BASE_DIR / "data" / "订单数据.xlsx"
METRICS_SQL = BASE_DIR / "sql" / "02_metrics.sql"
OUTPUT_DIR = BASE_DIR / "output"

DB_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
DB_PORT = os.getenv("MYSQL_PORT", "3306")
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
DB_NAME = os.getenv("MYSQL_DB", "bike_sales")

DB_URL = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    "?charset=utf8mb4"
)
