# 编码规范文档

> 与 `tech-stack.md` 一致：**FastAPI + SQLAlchemy + SQL Server + Vue 3**。

## 通用

- **用户可见文案**：中文；外媒标题保持英文。
- **编码**：UTF-8；仓库统一 **LF**。
- **密钥**：仅 `.env`，列入 `.gitignore`。

---

## 命名规范

| 类别 | 约定 | 示例 |
|------|------|------|
| Python 变量 / 函数 | `snake_case` | `fetch_rss_feed` |
| Python 类 | `PascalCase` | `ArticleService` |
| 常量 | `UPPER_SNAKE` | `MAX_RETRY` |
| Vue 组件 | `PascalCase.vue` | `RiskMap.vue` |
| API 路径 | `/api/` + 小写资源名 | `/api/articles` |
| **SQL Server 表** | `snake_case` 复数 | `articles`, `media_trust` |
| **SQL Server 列** | `snake_case` | `fake_score`, `published_at` |

---

## 代码结构

- 路由薄；业务在 `services/`；单文件建议 ≤300 行。
- 前端：`views/`、`components/charts/`、`api/client.ts`。
- 数据库访问：**SQLAlchemy 2.0** Session / `async` 方案与项目初始化保持一致；迁移用 **Alembic**。

---

## Python（FastAPI）

- 公开函数类型注解。
- 同步引擎常用 `Session` + `Depends(get_db)`；若用异步需 `AsyncSession` + `asyncmy` 等，全项目统一一种。
- 禁止 `eval()`；禁止日志打印 `DASHSCOPE_API_KEY`、Webhook 完整 URL、SMTP 密码。

---

## Vue / TypeScript

- Composition API + `<script setup lang="ts">`。
- API 基址 `import.meta.env.VITE_API_BASE`。

---

## HTTP 与错误

- 错误体：`{ "detail": "..." }`。

---

## 测试

- **pytest**；覆盖 URL 归一化、FakeScore、档位边界。

---

## Git

- 提交信息中文短句，单主题单提交。
