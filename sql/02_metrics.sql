USE bike_sales;
-- >>> Q1 月度销售与目标达成率
SELECT o.order_month                                   AS `月份`,
       ROUND(SUM(o.amount), 2)                         AS `销售额`,
       ROUND(t.target_amount, 2)                       AS `目标额`,
       ROUND(SUM(o.amount) / t.target_amount * 100, 1) AS `达成率%`
FROM orders o
JOIN (
    SELECT target_month, SUM(target_amount) AS target_amount
    FROM sales_target
    WHERE target_year = 2018
    GROUP BY target_month
) t ON t.target_month = o.order_month
GROUP BY o.order_month, t.target_amount
ORDER BY o.order_month;

-- >>> Q2 省份销售额 TOP5
SELECT province                                        AS `省份`,
       COUNT(*)                                        AS `订单数`,
       ROUND(SUM(amount), 2)                           AS `销售额`,
       ROUND(SUM(amount) / (SELECT SUM(amount) FROM orders) * 100, 1) AS `销售额占比%`
FROM orders
GROUP BY province
ORDER BY SUM(amount) DESC
LIMIT 5;

-- >>> Q3 产品销售结构
SELECT product_name                                    AS `产品`,
       COUNT(*)                                        AS `订单数`,
       SUM(qty)                                        AS `销量`,
       ROUND(SUM(amount), 2)                           AS `销售额`,
       ROUND(SUM(amount) / (SELECT SUM(amount) FROM orders) * 100, 1) AS `销售额占比%`
FROM orders
GROUP BY product_name
ORDER BY SUM(amount) DESC;

-- >>> Q4 销售代表业绩排名（含经理、年度目标、达成率）
SELECT s.manager_name                                  AS `销售经理`,
       s.sales_name                                    AS `销售代表`,
       ROUND(SUM(o.amount), 2)                         AS `销售额`,
       ROUND(tg.annual_target, 2)                      AS `年度目标`,
       ROUND(SUM(o.amount) / tg.annual_target * 100, 1) AS `年度达成率%`,
       RANK() OVER (ORDER BY SUM(o.amount) DESC)       AS `排名`
FROM orders o
JOIN sales_org s ON s.sales_id = o.sales_id
JOIN (
    SELECT sales_id, SUM(target_amount) AS annual_target
    FROM sales_target
    WHERE target_year = 2018
    GROUP BY sales_id
) tg ON tg.sales_id = s.sales_id
GROUP BY s.sales_id, s.manager_name, s.sales_name, tg.annual_target
ORDER BY SUM(o.amount) DESC;

-- >>> Q5 客户复购情况
SELECT COUNT(*)                                                       AS `客户总数`,
       SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END)                AS `复购客户数`,
       ROUND(SUM(CASE WHEN order_cnt >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS `客户复购率%`,
       ROUND(SUM(CASE WHEN order_cnt >= 2 THEN amount_sum ELSE 0 END) * 100.0 / SUM(amount_sum), 1) AS `复购客户销售额占比%`
FROM (
    SELECT customer_id, COUNT(*) AS order_cnt, SUM(amount) AS amount_sum
    FROM orders
    GROUP BY customer_id
) c;

-- >>> Q6 季度销售达成
SELECT c.quarter                                          AS `季度`,
       ROUND(SUM(o.amount), 2)                            AS `销售额`,
       ROUND(t.target_amount, 2)                          AS `目标额`,
       ROUND(SUM(o.amount) * 100.0 / t.target_amount, 1)  AS `达成率%`
FROM orders o
JOIN calendar c ON c.cal_month = o.order_month
JOIN (
    SELECT c2.quarter, SUM(st.target_amount) AS target_amount
    FROM sales_target st
    JOIN calendar c2 ON c2.cal_month = st.target_month
    GROUP BY c2.quarter
) t ON t.quarter = c.quarter
GROUP BY c.quarter, t.target_amount
ORDER BY c.quarter;

