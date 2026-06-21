# 第4章 验证与测试需求 — 测试样例

本目录包含与需求文档 **4.2 测试用例设计** 对应的自动化测试样例，基于项目后端 FastAPI API 实现；兼容性测试结合 Selenium 覆盖前端页面。

## 目录结构

```text
tests/
├── conftest.py                          # 公共 fixtures（内存 SQLite、Mock LLM、认证）
├── pytest.ini                           # pytest 配置
├── fixtures/
│   └── valid_health_10.csv              # 用例 1-03 测试数据（10 条记录）
├── functional/
│   ├── test_case_1_health_data.py       # 1-01 ~ 1-05 数据采集与看板
│   ├── test_case_2_health_plan.py       # 2-01 ~ 2-04 健康计划
│   └── test_case_3_chat.py              # 3-01 ~ 3-05 智能问答
├── performance/
│   └── test_performance.py              # 4.2.2 性能测试（阈值可在文件中调整）
└── compatibility/
    └── test_browser_compatibility.py    # 4.1.2 浏览器/设备兼容性样例
```

## 用例对照表

### 4.2.1 功能测试

| 编号 | 测试场景 | 测试文件 |
|------|----------|----------|
| 1-01 | 手动录入合法体重/血压/心率 | `functional/test_case_1_health_data.py` |
| 1-02 | 录入无效负心率 | 同上 |
| 1-03 | CSV 导入 10 条记录 | 同上 |
| 1-04 | 上传 .docx 非法格式 | 同上 |
| 1-05 | 看板折线/饼/柱状图展示 | 同上 |
| 2-01 | 有数据时生成健康计划 | `functional/test_case_2_health_plan.py` |
| 2-02 | 无数据时生成计划拦截 | 同上 |
| 2-03 | LLM 超时友好提示 | 同上 |
| 2-04 | 标记任务完成 | 同上 |
| 3-01 | 睡眠问答 + 免责声明 | `functional/test_case_3_chat.py` |
| 3-02 | 非健康问题拦截 | 同上 |
| 3-03 | 多轮对话上下文 | 同上 |
| 3-04 | 对话历史关键词搜索 | 同上 |
| 3-05 | 删除对话历史 | 同上 |

### 4.2.2 性能测试

| 编号 | 测试项 | 预期指标 | 测试文件 |
|------|--------|----------|----------|
| P-01 | 页面/API 加载 | 平均 ≤ 5 秒 | `performance/test_performance.py` |
| P-02 | 单条/批量录入 | 单条 ≤ 1s，10 条 ≤ 10s | 同上 |
| P-03 | AI 问答与计划生成 | ≤ 10 秒 | 同上 |
| P-04 | 看板 100 条渲染 | ≤ 3 秒 | 同上 |

### 4.1.2 兼容性测试

| 编号 | 测试场景 | 测试文件 |
|------|----------|----------|
| C-01 | Chrome / Firefox 首页加载 | `compatibility/test_browser_compatibility.py` |
| C-02 | 桌面/平板/移动端看板视口 | 同上 |
| C-03 | 数据录入页表单展示 | 同上 |

## 运行方式

在项目根目录执行：

```bash
# 方式一：直接使用当前 Python 环境
pip install -r backend/requirements.txt

# 运行全部功能 + 性能测试（默认跳过兼容性）
python -m pytest tests/ -v

# 仅功能测试
python -m pytest tests/functional/ -v

# 仅性能测试
python -m pytest tests/performance/ -v -m performance

# 兼容性测试（需先启动前后端，并安装 selenium）
pip install selenium
set RUN_COMPATIBILITY=1
set FRONTEND_URL=http://localhost:5173
python -m pytest tests/compatibility/ -v -m compatibility
```

### 推荐 conda 环境

Windows 开发者建议使用独立 conda 环境，避免本机 base 环境依赖不一致：

```bash
conda create -n intellihealth-qa python=3.12 -y
conda activate intellihealth-qa
python -m pip install -r backend/requirements.txt
python -m pytest tests/functional/ -v
```

如 PowerShell 中没有激活 conda，也可以使用：

```bash
conda run -n intellihealth-qa python -m pip install -r backend/requirements.txt
conda run -n intellihealth-qa python -m pytest tests/functional/ -v
```

### Windows 编码说明

`tests/pytest.ini` 已保持 ASCII 内容，避免 Windows 默认 GBK 环境读取 pytest 配置时报 `UnicodeDecodeError`。测试代码和文档仍使用 UTF-8 保存。

## 测试环境说明

- **数据库**：内存 SQLite（`DATABASE_URL=sqlite:///:memory:`）
- **LLM**：`LLM_PROVIDER=mock`，不调用真实智谱 API
- **环境隔离**：`tests/conftest.py` 会在导入 FastAPI 应用前强制设置测试环境变量，包括 `DATABASE_URL`、`LLM_PROVIDER`、`SECRET_KEY` 和 `APP_DEBUG`，避免误连本机真实数据库、真实 AI 服务，或被本机 `.env` 中的开发配置影响。
- **认证**：每个用例自动注册独立测试用户并获取 JWT
- **性能阈值**：定义在 `performance/test_performance.py` 顶部常量，实际压测时可按部署环境修改
- **兼容性**：默认跳过；设置 `RUN_COMPATIBILITY=1` 并在本地启动前后端后执行
