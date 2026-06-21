# IntelliHealth 智能健康管理平台

IntelliHealth 是一个面向个人健康管理场景的全栈 Web 应用，将结构化健康数据记录、趋势看板、AI 健康计划和多轮问答整合为完整使用闭环。

> [!IMPORTANT]
> 本项目仅提供一般性的健康信息与生活方式建议，不属于医疗器械，不能替代医生的诊断、治疗或紧急医疗服务。

![IntelliHealth 健康看板](docs/demo/images/SC-05_dashboard_ai_analysis.png)

## 核心功能

- 基于 JWT 的用户认证与资料管理
- 手动录入、批量录入和 CSV 导入健康数据
- 健康历史查询、筛选、管理与 CSV 导出
- 体重、血压、心率、睡眠和步数趋势看板
- AI 总结与单项指标趋势分析
- 饮食、运动、睡眠健康计划及任务跟踪
- 支持 Markdown 的多轮健康问答与历史搜索
- 针对紧急症状、用药、诊断和自伤风险的医疗安全分流
- 明确标识 `glm`、`mock`、`fallback`、`safety` 等回答来源
- 标准字体与大字体无障碍模式

## 系统架构

```text
Vue 3 + Vite 前端
        |
        | REST API / JWT
        v
FastAPI + SQLAlchemy 后端
        |
        +-- SQLite / MySQL
        |
        +-- GLM / Mock / 规则降级
```

更完整的设计说明参见[系统架构文档](docs/design/architecture.md)。

## 技术栈

| 模块 | 技术 |
| --- | --- |
| 前端 | Vue 3、Vite、Element Plus、ECharts、Pinia |
| 后端 | FastAPI、SQLAlchemy、Pydantic、JWT |
| 数据库 | SQLite（本地开发）、MySQL（部署） |
| AI | 智谱 GLM、确定性 Mock、规则降级 |
| 测试 | pytest、FastAPI TestClient、Selenium |
| 部署 | Docker、Railway、Netlify |

## 目录结构

```text
backend/       FastAPI 后端应用
frontend/      Vue 前端应用
database/      数据库结构与初始化脚本
data/          匿名化示例健康数据
docs/          架构、API、AI 与部署文档
scripts/       本地初始化与演示数据脚本
tests/         功能、性能、安全与兼容性测试
```

## 快速开始

### 1. 启动后端

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
python scripts\seed_demo.py
cd backend
uvicorn app.main:app --reload --port 8000
```

macOS 或 Linux 用户可使用：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
python scripts/seed_demo.py
cd backend
uvicorn app.main:app --reload --port 8000
```

默认配置使用 SQLite 和 Mock AI，不需要外部 API Key。

### 2. 启动前端

在新的终端中执行：

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

打开 `http://localhost:5173`。演示账号由 `scripts/seed_demo.py` 创建，可在运行脚本前通过 `DEMO_PASSWORD` 环境变量自定义密码。请勿在共享或公网环境复用本地演示密码。

## 接入真实 AI

在 `backend/.env` 或部署平台中配置：

```env
LLM_PROVIDER=zhipu
ZHIPU_API_KEY=replace-with-your-key
ZHIPU_MODEL=GLM-4.7-Flash
```

请勿将 AI 密钥写入 `VITE_*` 变量。Vite 环境变量会被打包到浏览器端，无法保密。

当外部模型不可用、超时或限流时，系统会根据配置返回 Mock 或规则降级结果，并通过来源字段向用户明确说明。

## 测试

```powershell
python -m pytest tests -q

cd frontend
npm run lint
npm run build
```

浏览器兼容性测试需要本机安装对应浏览器和 WebDriver，因此默认按环境条件选择执行。详细说明参见[测试文档](tests/README.md)。

## 项目文档

- [产品需求](docs/requirements/product_requirements.md)
- [系统架构](docs/design/architecture.md)
- [API 参考](docs/api/api_reference.md)
- [AI 方案](docs/ai/README.md)
- [部署指南](docs/deployment/README.md)
- [数据库与 API 设计](docs/api/database_and_api_design.md)

## 安全与隐私

- `.env`、本地数据库、日志、构建产物和依赖目录均由 `.gitignore` 排除
- 仓库中的环境配置仅包含占位符，不应提交真实密钥
- 示例健康数据为合成数据，不代表真实个人
- 生产环境会校验弱密钥、通配 Host/CORS 和缺失的 AI 凭据
- 公网部署应使用独立演示账号、非敏感数据和平台限流
- 建议在每次发布前执行依赖审计与 Secret Scan

## 协作者

感谢以下协作者共同参与项目设计、开发、测试与交付：

[@arcanevon](https://github.com/arcanevon) · [@xiaoya66](https://github.com/xiaoya66) · [@LUMiNA-SKY](https://github.com/LUMiNA-SKY) · [@Xi-Yu-2006](https://github.com/Xi-Yu-2006) · [@Qiuyi-Wen](https://github.com/Qiuyi-Wen) · [@NYFSYNXI](https://github.com/NYFSYNXI)

## 开源许可

本项目采用 [MIT License](LICENSE) 开源。
