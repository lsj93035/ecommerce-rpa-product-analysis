# Ecommerce RPA Product Analysis

基于影刀 RPA 的京东商品信息采集与竞品分析实践项目。

本项目以京东搜索页“蓝牙耳机”为示例，通过影刀 RPA 打开商品搜索页，执行页面滚动与 JavaScript 解析，采集商品名称、价格、店铺、评价数、优惠信息、商品链接等字段，并将结果写入 Excel，进一步完成去重、价格区间划分、关键词命中、竞品评分和 Top 商品推荐分析。

## 项目定位

本项目用于展示 RPA 在电商运营与竞品分析中的应用价值：把人工浏览、复制、整理商品信息的重复工作自动化，并将非结构化商品页面信息整理成可分析的数据表。

本项目为个人学习与作品集 Demo，不进行大规模采集，不绕过平台反爬机制，不采集用户隐私数据。

## 已完成内容

- 使用影刀 RPA 打开京东搜索页并采集“蓝牙耳机”商品数据。
- 采集商品名称、价格、店铺、评价数、优惠信息、商品链接、采集时间等字段。
- 使用 JavaScript 解析当前页面商品卡片。
- 将采集结果写入 Excel。
- 对价格、评价数、店铺类型等字段进行结构化处理。
- 完成商品去重、价格区间划分、关键词命中分析和竞品评分。
- 输出 Dashboard、Top Products、Analysis Summary、Data Quality、Run Log 等分析 Sheet。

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

### 影刀 RPA 流程截图

![影刀 RPA 流程](screenshots/yingdao-jd-rpa-flow.png)

### 京东搜索页运行截图

![京东搜索页运行](screenshots/jd-search-running.png)

### Excel Dashboard 展示图

![Excel Dashboard](screenshots/excel-dashboard.png)

### Top Products 展示图

![Top Products](screenshots/top-products.png)

### 分析总结展示图

![Analysis Summary](screenshots/analysis-summary.png)

## 数据文件

真实运行结果文件：

```text
data/jd_bluetooth_earphone_sample_v1_3.xlsx
```

该 Excel 包含：

- Raw_Data：原始采集数据与清洗字段
- Dashboard：核心指标看板
- Keyword_Dict：关键词字典
- Top_Products：推荐商品排行
- Analysis_Summary：分析总结
- Config_Info：运行配置
- Data_Quality：数据质量检查
- Run_Log：运行日志

## 字段设计

| 字段 | 说明 |
| --- | --- |
| platform | 平台名称 |
| keyword | 搜索关键词 |
| product_name | 商品名称 |
| price | 商品价格 |
| shop_name | 店铺名称 |
| comment_count | 评价数 |
| promotion | 优惠信息 |
| product_url | 商品链接 |
| collect_time | 采集时间 |
| price_numeric | 数值化价格 |
| price_band | 价格区间 |
| comment_count_numeric | 数值化评价数 |
| shop_type | 店铺类型 |
| hit_keywords | 命中卖点关键词 |
| rank_score | 竞品评分 |
| recommend_reason | 推荐理由 |

## 项目价值

- 将电商搜索页的非结构化信息整理为结构化 Excel 数据。
- 支持快速分析同类商品的价格带、店铺类型、评价量和标题卖点。
- 可用于产品运营、竞品分析、选品调研和简历作品展示。
- 流程可复用，更换关键词后可扩展到其他商品类目。

## 合规说明

本项目仅用于个人学习和小规模 RPA 自动化实践。采集范围控制在示例级数据量，不涉及账号绕过、验证码绕过、隐私数据采集或商业化数据转售。

## AI Data Analysis MVP

本项目还包含一个只读查询服务，用于把 Excel 商品数据接入 Dify 和 DeepSeek，形成“自然语言提问 → 结构化查询 → 数据接口 → AI 解释结果”的问数闭环。

当前 Dify 应用名称：`电商 AI 问数助手`

已验证的问题类型：

- 当前商品一共有多少条？→ 返回 36 条
- 评价数最高的前 5 个商品？→ 返回商品名称、价格、店铺、评价数和链接
- 标题中最常见的卖点词有哪些？→ 返回蓝牙、降噪、无线、运动、长续航等词频结果

### AI 问数架构

```text
用户自然语言问题
        ↓
Dify + DeepSeek：识别问题并生成 QueryRequest
        ↓
FastAPI /query：执行白名单查询
        ↓
SQLite 商品数据
        ↓
Dify + DeepSeek：解释结果并生成中文回答
```

FastAPI 只读访问 SQLite，不接受任意 SQL 或 Python；查询字段、操作和比较符均经过白名单校验。Dify 在 Docker 中访问宿主机服务时，HTTP Request 使用：

```text
http://host.docker.internal:8000/query
```

### AI 问数 MVP 文件

- `app.py`：FastAPI 查询服务
- `import_excel.py`：将 Excel 导入 SQLite
- `tests/test_api.py`：接口测试
- `docs/dify-integration.md`：Dify 接入步骤
- `docs/dify-system-prompt.md`：Dify 系统提示词
- `docs/dify-validation.md`：验收记录与故障排查
- `docs/demo-script.md`：3 个问题的演示脚本与面试讲法

### Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Import the Excel data

```powershell
python import_excel.py --excel data\jd_bluetooth_earphone_sample_v1_3.xlsx --db data\ecommerce.db
```

### Start the FastAPI service

```powershell
uvicorn app:app --host 127.0.0.1 --port 8000
```

Health check: `http://127.0.0.1:8000/health`

The service exposes `POST /query` for the supported operations: `filter`, `top_n`, `aggregate`, `compare`, `keyword_frequency`, and `price_band`. The query layer uses a field/operator whitelist and does not execute arbitrary SQL or Python. See [docs/dify-integration.md](docs/dify-integration.md) for the Dify HTTP Request configuration.
