# 数据库设计文档

## ER 关系图

![IntelliHealth 数据库 ER 关系图](../docs/design/uml/er_diagram.png)

> 可编辑源文件：`docs/design/uml/er_diagram.drawio`

## 表清单

| 表名 | 说明 | 主键 | 外键 |
|------|------|------|------|
| users | 用户账户 | id | — |
| health_data | 健康数据记录 | id | user_id → users.id |
| health_plans | 健康计划 | id | user_id → users.id |
| health_tasks | 健康任务 | id | plan_id → health_plans.id |
| chat_sessions | 问答会话 | id | user_id → users.id |
| chat_messages | 问答消息 | id | session_id → chat_sessions.id |
| alert_records | 报警记录 | id | user_id → users.id |

## 支持的健康指标类型

| data_type | 中文名 | 单位 | 最小值 | 最大值 |
|-----------|--------|------|--------|--------|
| weight | 体重 | kg | 20 | 300 |
| blood_pressure_systolic | 收缩压 | mmHg | 60 | 250 |
| blood_pressure_diastolic | 舒张压 | mmHg | 40 | 150 |
| heart_rate | 心率 | bpm | 30 | 220 |
| sleep_hours | 睡眠时长 | h | 0 | 24 |
| steps | 步数 | 步 | 0 | 100000 |
