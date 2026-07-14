# Dify 接入说明

## 本地启动查询服务

先导入当前 Excel：

```powershell
python import_excel.py `
  --excel data/jd_bluetooth_earphone_sample_v1_3.xlsx `
  --db data/ecommerce.db
```

再启动 FastAPI：

```powershell
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

验证：

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/health
```

## Dify 工作流

推荐节点：

```text
用户问题
↓
DeepSeek-v4-flash
↓ 输出结构化QueryRequest JSON
HTTP Request /query
↓
DeepSeek-v4-flash
↓
最终回答
```

HTTP Request 配置：

```text
Method: POST
URL: http://host.docker.internal:8000/query
Content-Type: application/json
```

当前工作流节点建议保持为：

```text
用户输入
↓
LLM：将自然语言转换为 QueryRequest JSON
↓
HTTP 请求：POST /query
↓
LLM：根据 rows、metrics、evidence 生成中文回答
↓
直接回复
```

LLM 的 HTTP 请求节点不要直接把自然语言传给 FastAPI；应先由第一个 LLM 生成结构化 JSON，再由 HTTP 节点调用接口。

请求体示例：

```json
{
  "operation": "filter",
  "conditions": {
    "price_numeric": {"lt": 200},
    "comment_count_numeric": {"gte": 10000}
  },
  "sort_by": "rank_score",
  "sort_order": "desc",
  "limit": 10
}
```

## 支持的操作

- `filter`：按字段筛选
- `top_n`：按字段排序并返回Top N
- `aggregate`：计数、平均值、最大值、最小值
- `compare`：按商品链接或名称对比
- `keyword_frequency`：标题卖点词频统计
- `price_band`：价格区间统计

FastAPI 只接受白名单字段和操作，不执行 Dify 生成的任意 SQL 或 Python。

## 可导入的 OpenAPI 工具

仓库还提供了 `docs/dify-query-openapi.yaml`。在 Dify 中将它导入为自定义
OpenAPI 工具，然后使用 `queryEcommerceData` 操作。这个 schema 明确限制了
操作和字段，避免模型把自然语言问题转换成任意 SQL 或 Python。

Dify 在 Docker 中运行时，FastAPI 要绑定到容器可访问的地址：

```powershell
uvicorn app:app --host 0.0.0.0 --port 8000
```

工具基础地址使用 `http://host.docker.internal:8000`。把
`docs/dify-system-prompt.md` 的内容放到 Dify 应用的系统提示词中。

## 当前验收结果

已验证 Dify 可以完成以下三类问题：

1. 总量统计：当前商品共有 36 条。
2. 排序查询：返回评价数最高的前 5 个商品。
3. 词频分析：返回标题中的高频卖点词及出现次数。

接口对 Dify 可能产生的两种格式差异做了兼容：单查询对象被包成单元素数组，以及未使用的 `metric` 被发送为 `null`。详细记录见 [dify-validation.md](dify-validation.md)。
