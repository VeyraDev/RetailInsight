# RetailInsight 后端

FastAPI + SQLAlchemy + JWT 认证。

## 环境要求

- Python 3.11+

## 快速启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # 首次使用
python -m app.scripts.init_db
python -m app.scripts.run_server
```

默认 API 文档：http://127.0.0.1:35123/docs

> Windows 请勿使用 `uvicorn --reload`，易报 WinError 10013。

## 目录结构

```
app/
  main.py           # 入口
  core/             # 配置、数据库、安全
  models/           # ORM 模型（10 张表）
  schemas/          # Pydantic 模型
  repositories/     # 数据访问层
  auth/             # 认证模块（router → service → repository）
  scripts/init_db.py
```

## 认证接口

| 路径 | 方法 | 说明 |
|------|------|------|
| `/api/auth/register` | POST | 注册 |
| `/api/auth/login` | POST | 登录 |
| `/api/auth/profile` | GET | 当前用户（需 Bearer Token） |
