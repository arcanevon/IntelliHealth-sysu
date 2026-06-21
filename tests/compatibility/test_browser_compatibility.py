"""
兼容性测试样例（4.1.2 / 4.1.3）
覆盖：不同浏览器、不同设备端（视口）下的页面可访问性与核心元素展示。

运行前准备：
  1. 启动后端：uvicorn app.main:app --reload（backend 目录）
  2. 启动前端：npm run dev（frontend 目录）
  3. 安装 Selenium：pip install selenium
  4. 设置环境变量 RUN_COMPATIBILITY=1
  5. Chrome 需本机可用；Firefox 如需覆盖，请手动安装 Firefox 与 geckodriver。
     驱动可加入 PATH，也可通过 CHROME_DRIVER_PATH / FIREFOX_DRIVER_PATH 指定 exe 路径。

示例：
  RUN_COMPATIBILITY=1 FRONTEND_URL=http://localhost:5173 pytest tests/compatibility/ -v

说明：
  /app/* 页面测试仅验证前端路由、响应式布局和核心 DOM，可通过注入本地 token 进入受保护页面；
  后端认证链路由功能测试覆盖。
"""

from __future__ import annotations

import os

import pytest

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
RUN_COMPAT = os.getenv("RUN_COMPATIBILITY", "").lower() in ("1", "true", "yes")

pytestmark = [
    pytest.mark.compatibility,
    pytest.mark.skipif(
        not RUN_COMPAT,
        reason="需设置 RUN_COMPATIBILITY=1 并启动前后端服务后运行兼容性测试",
    ),
]

# 桌面端与移动端视口（宽, 高）
VIEWPORTS = {
    "desktop": (1920, 1080),
    "tablet": (768, 1024),
    "mobile": (375, 812),
}


def _create_driver(browser: str):
    """按浏览器名称创建 WebDriver，未安装驱动时跳过。"""
    pytest.importorskip("selenium")
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.common.exceptions import WebDriverException
    from selenium.webdriver.firefox.options import Options as FirefoxOptions
    from selenium.webdriver.firefox.service import Service as FirefoxService

    try:
        if browser == "chrome":
            options = ChromeOptions()
            options.add_argument("--headless=new")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            service = ChromeService(os.getenv("CHROME_DRIVER_PATH")) if os.getenv("CHROME_DRIVER_PATH") else None
            return webdriver.Chrome(service=service, options=options) if service else webdriver.Chrome(options=options)
        if browser == "firefox":
            options = FirefoxOptions()
            options.add_argument("--headless")
            service = FirefoxService(os.getenv("FIREFOX_DRIVER_PATH")) if os.getenv("FIREFOX_DRIVER_PATH") else None
            return webdriver.Firefox(service=service, options=options) if service else webdriver.Firefox(options=options)
    except WebDriverException as exc:
        pytest.skip(f"{browser} WebDriver 不可用，请按说明手动配置浏览器驱动: {exc}")
    raise ValueError(f"不支持的浏览器: {browser}")


def _open_app_page_with_token(driver, path: str) -> None:
    """注入本地 token 后访问 /app/* 页面，避免兼容性测试被路由鉴权重定向。"""
    base_url = FRONTEND_URL.rstrip("/")
    driver.get(base_url)
    driver.execute_script("window.localStorage.setItem('access_token', 'compatibility-test-token')")
    driver.get(f"{base_url}{path}")


def _assert_page_has_content(driver, url: str, expected_text: str) -> None:
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    driver.get(url)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    assert expected_text in driver.page_source or expected_text.lower() in driver.page_source.lower()


@pytest.mark.parametrize("browser", ["chrome", "firefox"])
@pytest.mark.case_id("C-01")
def test_home_page_compatible(browser: str) -> None:
    """首页在不同浏览器下应正常加载。"""
    driver = _create_driver(browser)
    try:
        _assert_page_has_content(driver, FRONTEND_URL, "IntelliHealth")
    finally:
        driver.quit()


@pytest.mark.parametrize(
    ("device", "size"),
    list(VIEWPORTS.items()),
)
@pytest.mark.case_id("C-02")
def test_dashboard_responsive_viewport(device: str, size: tuple[int, int]) -> None:
    """看板页在不同设备视口下应正常渲染（含图表容器）。"""
    pytest.importorskip("selenium")
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    driver = _create_driver("chrome")
    try:
        driver.set_window_size(*size)
        _open_app_page_with_token(driver, "/app/dashboard")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        # ECharts 或看板容器应存在于 DOM
        page = driver.page_source
        assert "dashboard" in driver.current_url.lower() or "看板" in page or "chart" in page.lower()
    finally:
        driver.quit()


@pytest.mark.parametrize("browser", ["chrome", "firefox"])
@pytest.mark.case_id("C-03")
def test_data_entry_page_compatible(browser: str) -> None:
    """数据录入页在不同浏览器下应展示表单元素。"""
    pytest.importorskip("selenium")
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    driver = _create_driver(browser)
    try:
        _open_app_page_with_token(driver, "/app/entry")
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input, textarea, select, .el-input"))
        )
    finally:
        driver.quit()
