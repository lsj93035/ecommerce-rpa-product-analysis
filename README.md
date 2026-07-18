# 电商 RPA 商品采集与竞品分析实践

> 基于影刀 RPA 的京东商品采集、Excel 分析与 Dify AI 问数 MVP。

[![RPA](https://img.shields.io/badge/RPA-%E5%BD%B1%E5%88%80-0f766e)](https://www.yingdao.com/)
[![Excel](https://img.shields.io/badge/Excel-analysis-217346?logo=microsoftexcel&logoColor=white)](./data)
[![FastAPI](https://img.shields.io/badge/FastAPI-query-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Dify](https://img.shields.io/badge/Dify-AI%20%E9%97%AE%E6%95%B0-111827)](https://dify.ai/)

## 项目定位

本项目展示 RPA 在电商运营和竞品分析中的应用：将人工浏览、复制、整理商品信息的重复工作自动化，再把商品页面信息转成可分析的 Excel 数据。

示例关键词为“蓝牙耳机”。影刀 RPA 负责页面操作与采集，Excel 负责结果沉淀，后续通过数据清洗、价格带、卖点关键词、竞品评分和 Top Products 分析支持运营判断。

## 核心数据流

```mermaid
flowchart LR
    A[京东搜索页] --> B[影刀 RPA<br/>滚动与页面解析]
    B --> C[商品字段]
    C --> D[Excel / Raw_Data]
    D --> E[清洗与结构化]
    E --> F[Dashboard / Top Products]
    E --> G[FastAPI /query]
    G --> H[Dify + DeepSeek<br/>AI 问数解释]
```

## 已实现能力

- 使用影刀 RPA 打开京东搜索页并采集示例商品。
- 采集商品名称、价格、店铺、评价数、优惠、链接和采集时间。
- 使用 JavaScript 解析当前页面商品卡片。
- 将采集结果写入 Excel。
- 结构化价格、评价数、店铺类型、卖点关键词和竞品评分。
- 完成商品去重、价格区间、关键词命中和 Top Products 分析。
- 输出 Dashboard、Analysis Summary、Data Quality 和 Run Log 等 Sheet。
- 提供只读 FastAPI 查询服务，接入 Dify/DeepSeek AI 问数 MVP。

## 核心结果

| 指标 | 结果 |
| --- | --- |
| 采集平台 | 京东 |
| 采集关键词 | 蓝牙耳机 |
| 采集商品数 | 36 |
| 去重后商品数 | 36 |
| 重复商品数 | 0 |
| 最低价 | 74.38 元 |
| 最高价 | 1319.00 元 |
| 平均价 | 237.35 元 |
| 高频关键词 | 蓝牙、降噪、无线、运动、长续航、苹果 |

## 项目截图

### 影刀 RPA 流程

![影刀 RPA 流程](screenshots/yingdao-jd-rpa-flow.png)

### Excel Dashboard

![Excel Dashboard](screenshots/excel-dashboard.png)

### Top Products

![Top Products](screenshots/top-products.png)

### 分析总结

![分析总结](screenshots/analysis-summary.png)

## 数据文件

真实运行结果文件：`data/jd_bluetooth_earphone_sample_v1_3.xlsx`

该 Excel 包含：

- `Raw_Data`：原始采集数据与清洗字段
- `Dashboard`：核心指标看板
- `Keyword_Dict`：关键词字典
- `Top_Products`：推荐商品排行
- `Analysis_Summary`：分析总结
- `Config_Info`：运行配置
- `Data_Quality`：数据质量检查
- `Run_Log`：运行日志

## 字段设计

| 字段 | 说明 |
| --- | --- |
| `platform` / `keyword` | 平台名称 / 搜索关键词 |
| `product_name` / `product_url` | 商品名称 / 商品链接 |
| `price` / `price_numeric` | 原始价格 / 数值化价格 |
| `shop_name` / `shop_type` | 店铺名称 / 店铺类型 |
| `comment_count` / `comment_count_numeric` | 原始评价数 / 数值化评价数 |
| `promotion` / `collect_time` | 优惠信息 / 采集时间 |
| `price_band` / `hit_keywords` | 价格区间 / 命中卖点关键词 |
| `rank_score` / `recommend_reason` | 竞品评分 / 推荐理由 |

## AI 问数 MVP

项目还包含一个只读查询服务，将 Excel 商品数据接入 Dify 和 DeepSeek，形成“自然语言提问 → 结构化查询 → 白名单 API → AI 解释”的闭环。

```text
用户自然语言问题
        ↓
Dify + DeepSeek：识别问题并生成 QueryRequest
        ↓
FastAPI /query：执行白名单查询
        ↓
SQLite 商品数据
        ↓
Dify + DeepSeek：解释查询结果
```

FastAPI 只读访问 SQLite，不接受任意 SQL 或 Python。查询字段、操作和比较符均经过白名单校验。Dify Docker 访问宿主机服务时使用：

```text
http://host.docker.internal:8000/query
```

验证过的问题类型包括：商品数量、评价数 Top N、标题卖点词频和价格区间。

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python import_excel.py --excel data\jd_bluetooth_earphone_sample_v1_3.xlsx --db data\ecommerce.db
uvicorn app:app --host 127.0.0.1 --port 8000
```

健康检查：`http://127.0.0.1:8000/health`

支持的 `/query` 操作：`filter`、`top_n`、`aggregate`、`compare`、`keyword_frequency`、`price_band`。

## 项目价值

- 把非结构化商品页面信息整理成结构化 Excel 数据。
- 支持价格带、店铺类型、评价量和标题卖点分析。
- 可用于产品运营、竞品分析、选品调研和作品集展示。
- 更换关键词后可以复用到其他商品类目。

## 合规与边界

本项目仅用于个人学习和小规模 RPA 自动化实践，不涉及账号绕过、验证码绕过、隐私数据采集或商业化数据转售。影刀 RPA、Dify 和模型供应商属于外部运行环境。

更多接入与验证说明见：

- [Dify 接入说明](docs/dify-integration.md)
- [Dify 系统提示词](docs/dify-system-prompt.md)
- [Dify 验收与故障排查](docs/dify-validation.md)
- [演示脚本](docs/demo-script.md)
