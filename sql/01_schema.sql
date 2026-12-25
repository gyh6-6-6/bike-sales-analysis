CREATE DATABASE IF NOT EXISTS bike_sales DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE bike_sales;

-- 清洗后的订单明细（事实表）
DROP TABLE IF EXISTS orders;
CREATE TABLE orders (
  order_id      VARCHAR(16)  NOT NULL COMMENT '订单编号',
  customer_id   VARCHAR(16)  NOT NULL COMMENT '客户ID',
  customer_name VARCHAR(64)           COMMENT '客户名称',
  province      VARCHAR(16)           COMMENT '客户省份（已去空格）',
  sales_id      VARCHAR(16)           COMMENT '销售代表ID',
  order_date    DATE                  COMMENT '下单日期',
  order_year    SMALLINT              COMMENT '下单年份',
  order_month   TINYINT               COMMENT '下单月份',
  product_id    VARCHAR(16)           COMMENT '产品ID',
  product_name  VARCHAR(32)           COMMENT '产品名称',
  qty           INT                   COMMENT '数量',
  price         DECIMAL(12,4)         COMMENT '单价',
  amount        DECIMAL(14,3)         COMMENT '金额',
  PRIMARY KEY (order_id),
  KEY idx_date (order_date),
  KEY idx_province (province),
  KEY idx_sales (sales_id),
  KEY idx_product (product_id)
) ENGINE = InnoDB COMMENT = '订单明细';

-- 销售架构（销售代表 → 销售经理）
DROP TABLE IF EXISTS sales_org;
CREATE TABLE sales_org (
  sales_id     VARCHAR(16) NOT NULL COMMENT '销售代表ID',
  sales_name   VARCHAR(32)          COMMENT '销售代表姓名',
  manager_name VARCHAR(32)          COMMENT '销售经理姓名',
  PRIMARY KEY (sales_id)
) ENGINE = InnoDB COMMENT = '销售架构';

-- 月度销售目标
DROP TABLE IF EXISTS sales_target;
CREATE TABLE sales_target (
  sales_id      VARCHAR(16) NOT NULL COMMENT '销售代表ID',
  sales_name    VARCHAR(32)          COMMENT '销售代表姓名',
  target_year   SMALLINT    NOT NULL COMMENT '目标年份',
  target_month  TINYINT     NOT NULL COMMENT '目标月份',
  target_amount DECIMAL(12,2)        COMMENT '月度业绩目标',
  PRIMARY KEY (sales_id, target_year, target_month)
) ENGINE = InnoDB COMMENT = '销售目标';

-- 时间维度（年份 / 月份 / 季度）
DROP TABLE IF EXISTS calendar;
CREATE TABLE calendar (
  cal_year  SMALLINT NOT NULL COMMENT '年份',
  cal_month TINYINT  NOT NULL COMMENT '月份',
  quarter   TINYINT           COMMENT '季度（1-4）',
  PRIMARY KEY (cal_year, cal_month)
) ENGINE = InnoDB COMMENT = '时间维度';
