# Dify AI 问数 MVP 验收记录

## 验收环境

- Dify：本地 Docker 部署
- 模型：DeepSeek-v4-flash
- 查询服务：FastAPI + SQLite
- Dify 应用：电商 AI 问数助手
- 数据源：`data/jd_bluetooth_earphone_sample_v1_3.xlsx`
- 商品记录：36 条

## 已通过用例

| 问题 | 预期结果 | 实际结果 |
| --- | --- | --- |
| 当前商品一共有多少条？ | 返回商品总数 | 36 条 |
| 评价数最高的前5个商品？ | 按评价数降序返回5条商品 | 通过 |
| 标题中最常见的卖点词有哪些？ | 返回关键词及出现次数 | 通过 |

高频卖点词验收结果：

```text
蓝牙：29 次
降噪：20 次
无线：15 次
运动：14 次
长续航：12 次
```

## 关键故障与修复

### 1. Dify 将单条查询包成数组

部分复杂问题会把 QueryRequest 发送成单元素数组。FastAPI 现在兼容：

- 单个 QueryRequest 对象
- 只包含一个 QueryRequest 的数组

多元素数组仍然拒绝，避免一次请求执行多个未预期操作。

### 2. Dify 将未使用的 metric 发送为 null

Top N 查询不需要聚合指标，但 Dify 可能发送 `metric: null`。服务现在将 null 解释为默认的 `count`，同时保留对非法指标值的校验。

## 本地验证命令

激活虚拟环境后，在项目目录执行：

```powershell
python -m unittest tests.test_api -v
```

预期：5 个测试全部通过。

启动服务：

```powershell
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

预期返回 `status: ok` 和 `product_count: 36`。

## 常见问题

### Dify 返回 422

先查看 Dify HTTP 请求节点的“上次运行”，重点检查：

- 请求地址是否为 `http://host.docker.internal:8000/query`
- FastAPI 是否仍在 8000 端口运行
- 请求体是否为一个对象或单元素数组
- `metric` 是否为 `null`、`count`、`avg`、`min` 或 `max`

### Dify 无法连接 FastAPI

FastAPI 必须绑定到 `0.0.0.0`，不能只绑定 `127.0.0.1`，因为 Dify HTTP 节点运行在 Docker 容器中。

### DeepSeek 连接失败

先检查 Dify 模型供应商配置和 API Key；如果服务在 Docker 中，确认代理配置没有把内部服务地址转发到外部代理。

## 当前边界

这是一个只读、学习型 MVP：

- 不执行任意 SQL
- 不修改原始 Excel
- 不绕过京东登录、验证码或访问限制
- 目前数据是一次导入的商品快照，不是实时京东 API 数据
