# RetailInsight

面向零售销售场景的交互式数据分析与智能决策平台。

> 代码位于本目录；文档与工具位于上级目录 `../docs/`、`../vibecoding-workflow/`。

## 目录结构

```
交互式数据分析系统/
├── RetailInsight/          ← 本项目代码（backend + frontend + data）
├── docs/                   ← 需求、架构、阶段文档
└── vibecoding-workflow/    ← 开发工作流
```

## 技术栈

- **前端**：Vue 3 + TypeScript + Vite + Element Plus
- **后端**：FastAPI + SQLAlchemy
- **数据库**：SQLite

## 快速启动

### 1. 后端（推荐用启动脚本，**不要加 `--reload`**）

```bash
cd RetailInsight/backend
pip install -r requirements.txt
python -m app.scripts.init_db
python -m app.scripts.run_server
```

默认地址：http://127.0.0.1:35123/docs

等价命令（无热重载）：

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 35123
```

> **Windows 注意**：`uvicorn ... --reload` 在本机易报 `WinError 10013`，与端口号无关。请去掉 `--reload`，或用上面的 `run_server.py`。

### 2. 前端（默认端口 **5174**，避免与占用 5173 的其他项目冲突）

```bash
cd RetailInsight/frontend
npm install
npm run dev
```

浏览器访问：http://localhost:5174

若 5174 也被占用，Vite 会自动尝试下一端口；请将 `backend/.env` 中 `CORS_ORIGINS` 加上实际前端地址。

## 端口说明

| 端口 | 默认用途 | 常见问题 |
|------|----------|----------|
| 8088 | 曾用后端端口 | 可能被其他进程占用 |
| **35123** | **RetailInsight 后端（当前默认）** | 推荐 |
| 5174 | RetailInsight 前端 | 推荐 |

### `WinError 10013` 最常见原因（本机）

1. **使用了 `--reload`**：Windows 上 uvicorn 热重载容易触发 10013，**请先去掉 `--reload` 再试**
2. Windows 系统保留端口段（8000、8088 等可能都在保留范围内）
3. 端口已被占用（较少表现为 10013，但也可能）

**推荐启动方式：**

```bash
python -m app.scripts.run_server
```

## 当前进度

- **Stage 0–3**（已完成）：认证、数据集、质量、清洗、统计、ML、可视化
- **Stage 4**（已完成）：HTML/PDF 报告、导出中心、Excel/PNG 导出、Isolation Forest、MySQL 可切换

详见 [`../docs/stages/stage4-summary.md`](../docs/stages/stage4-summary.md)

### MySQL（可选）

默认 SQLite。切换步骤见 `backend/.env.example`。

### Stage 4 验证

```bash
cd backend && pip install -r requirements.txt
python ../scripts/verify_stage4.py
python -m pytest tests/ -q
```

## 示例数据

将 Kaggle [Superstore Sales](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) CSV 放入 `RetailInsight/data/sample/superstore.csv`。

## 文档（上级目录）

- [开发执行计划](../docs/development-plan.md)
- [架构设计（零售）](../docs/零售.md)
- [Stage 0 总结](../docs/stages/stage0-summary.md)
