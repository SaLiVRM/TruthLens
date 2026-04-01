# edge（树莓派侧 MVP）

该目录用于演示“边缘侧同步高风险并触发告警”。

实现策略（MVP）：
- 由 `edge/sync.py` 拉取后端 `GET /api/articles` 的高风险列表
- 本地 `edge_alerts_cache.json` 去重，避免重复推送
- 通过钉钉自定义机器人 Webhook 推送（优先）或可选调用后端 `/api/edge/alerts`

## 运行方式（本机演示也可）

1. 安装依赖

```powershell
cd edge
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

2. 设置环境变量

```powershell
$env:DINGTALK_WEBHOOK_URL="你的webhook地址"
$env:BACKEND_BASE_URL="http://127.0.0.1:8089"  # 可选，默认同样
```

3. Dry run（只打印，不推送）

```powershell
.\.venv\Scripts\python sync.py --dry-run
```

4. 正式运行

```powershell
.\.venv\Scripts\python sync.py
```

