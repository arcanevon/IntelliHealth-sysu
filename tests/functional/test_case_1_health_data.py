"""
功能测试用例 1-01 ~ 1-05
覆盖：手动录入、CSV 导入、健康看板展示
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from conftest import API_PREFIX, FIXTURES_DIR

pytestmark = pytest.mark.usefixtures("client")


@pytest.mark.case_id("1-01")
def test_1_01_manual_entry_valid_data(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户手动录入合法的体重(120斤≈60kg)、血压(120/80)、心率(72)数据。"""
    record_time = datetime.now(timezone.utc).isoformat()
    entries = [
        {"data_type": "weight", "value": 60.0, "unit": "kg", "record_time": record_time, "note": "120斤"},
        {"data_type": "blood_pressure_systolic", "value": 120.0, "unit": "mmHg", "record_time": record_time},
        {"data_type": "blood_pressure_diastolic", "value": 80.0, "unit": "mmHg", "record_time": record_time},
        {"data_type": "heart_rate", "value": 72.0, "unit": "bpm", "record_time": record_time},
    ]
    created_ids: list[int] = []
    for payload in entries:
        resp = client.post(f"{API_PREFIX}/health-data", headers=auth_headers, json=payload)
        assert resp.status_code == 201, resp.text
        created_ids.append(resp.json()["id"])

    list_resp = client.get(f"{API_PREFIX}/health-data", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= len(entries)

    dash_resp = client.get(f"{API_PREFIX}/dashboard?days=7", headers=auth_headers)
    assert dash_resp.status_code == 200
    summary = dash_resp.json()["latest_summary"]
    assert summary["weight"] == 60.0
    assert summary["blood_pressure_systolic"] == 120.0
    assert summary["blood_pressure_diastolic"] == 80.0
    assert summary["heart_rate"] == 72.0
    assert len(created_ids) == 4


@pytest.mark.case_id("1-02")
def test_1_02_invalid_negative_heart_rate(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户尝试录入心率为 -10 的无效数据，系统应拦截。"""
    resp = client.post(
        f"{API_PREFIX}/health-data",
        headers=auth_headers,
        json={
            "data_type": "heart_rate",
            "value": -10,
            "unit": "bpm",
            "record_time": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert resp.status_code == 400
    assert resp.json()["detail"] == "心率不能为负数"

    list_resp = client.get(f"{API_PREFIX}/health-data?data_type=heart_rate", headers=auth_headers)
    assert list_resp.json()["total"] == 0


@pytest.mark.case_id("1-03")
def test_1_03_csv_import_valid_10_records(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户上传格式正确的 CSV 健康数据文件（10 条记录）。"""
    csv_path = FIXTURES_DIR / "valid_health_10.csv"
    with csv_path.open("rb") as f:
        resp = client.post(
            f"{API_PREFIX}/health-data/import",
            headers=auth_headers,
            files={"file": ("valid_health_10.csv", f, "text/csv")},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["success_count"] == 10
    assert body["failure_count"] == 0
    assert body["message"] == "成功导入10条记录"

    list_resp = client.get(f"{API_PREFIX}/health-data", headers=auth_headers)
    assert list_resp.json()["total"] == 10

    dashboard_resp = client.get(f"{API_PREFIX}/dashboard?days=7", headers=auth_headers)
    assert dashboard_resp.status_code == 200
    assert dashboard_resp.json()["charts"], "导入历史 CSV 后，看板应展示最近一段有效数据"


@pytest.mark.case_id("1-04")
def test_1_04_csv_import_invalid_file_format(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户上传格式错误的文件（如 .docx），系统应拦截。"""
    fake_docx = b"PK\x03\x04fake-docx-content"
    resp = client.post(
        f"{API_PREFIX}/health-data/import",
        headers=auth_headers,
        files={"file": ("report.docx", fake_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"] == "请上传CSV或Excel格式文件"


@pytest.mark.case_id("1-05")
def test_1_05_dashboard_displays_charts_with_week_data(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """用户查看健康看板（已有一周数据），应正确显示折线图、饼图、柱状图。"""
    resp = client.get(f"{API_PREFIX}/dashboard?days=7", headers=week_health_data)
    assert resp.status_code == 200
    data = resp.json()
    charts = data["charts"]
    assert len(charts) >= 3

    chart_types = {c["chart_type"] for c in charts}
    assert "line" in chart_types
    assert "pie" in chart_types
    assert "bar" in chart_types

    for chart in charts:
        assert len(chart["series"]) >= 1
        assert chart["data_type"] in data["latest_summary"]
        assert data["latest_summary"][chart["data_type"]] is not None


@pytest.mark.case_id("1-06")
def test_1_06_batch_entry_is_atomic(client: TestClient, auth_headers: dict[str, str]) -> None:
    record_time = datetime.now(timezone.utc).isoformat()
    resp = client.post(
        f"{API_PREFIX}/health-data/batch",
        headers=auth_headers,
        json={
            "records": [
                {
                    "data_type": "weight",
                    "value": 65,
                    "unit": "kg",
                    "record_time": record_time,
                },
                {
                    "data_type": "heart_rate",
                    "value": -1,
                    "unit": "bpm",
                    "record_time": record_time,
                },
            ]
        },
    )

    assert resp.status_code == 400
    listed = client.get(f"{API_PREFIX}/health-data", headers=auth_headers)
    assert listed.json()["total"] == 0


@pytest.mark.case_id("1-07")
def test_1_07_batch_entry_creates_linked_alerts(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    record_time = datetime.now(timezone.utc).isoformat()
    resp = client.post(
        f"{API_PREFIX}/health-data/batch",
        headers=auth_headers,
        json={
            "records": [
                {
                    "data_type": "weight",
                    "value": 65,
                    "unit": "kg",
                    "record_time": record_time,
                },
                {
                    "data_type": "blood_pressure_systolic",
                    "value": 150,
                    "unit": "mmHg",
                    "record_time": record_time,
                },
            ]
        },
    )

    assert resp.status_code == 201, resp.text
    records = resp.json()["items"]
    abnormal = next(item for item in records if item["data_type"] == "blood_pressure_systolic")
    alerts = client.get(f"{API_PREFIX}/alerts", headers=auth_headers).json()["items"]
    assert len(alerts) == 1
    assert alerts[0]["health_data_id"] == abnormal["id"]
    assert alerts[0]["data_value"] == 150


@pytest.mark.case_id("1-08")
def test_1_08_updating_and_deleting_health_data_keeps_alert_consistent(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    created = client.post(
        f"{API_PREFIX}/health-data",
        headers=auth_headers,
        json={
            "data_type": "heart_rate",
            "value": 120,
            "unit": "bpm",
            "record_time": datetime.now(timezone.utc).isoformat(),
        },
    ).json()
    alerts = client.get(f"{API_PREFIX}/alerts", headers=auth_headers).json()["items"]
    assert len(alerts) == 1
    assert alerts[0]["health_data_id"] == created["id"]

    normalized = client.put(
        f"{API_PREFIX}/health-data/{created['id']}",
        headers=auth_headers,
        json={"value": 72},
    )
    assert normalized.status_code == 200
    assert client.get(f"{API_PREFIX}/alerts", headers=auth_headers).json()["total"] == 0

    abnormal = client.put(
        f"{API_PREFIX}/health-data/{created['id']}",
        headers=auth_headers,
        json={"value": 115},
    )
    assert abnormal.status_code == 200
    assert client.get(f"{API_PREFIX}/alerts", headers=auth_headers).json()["total"] == 1

    deleted = client.delete(
        f"{API_PREFIX}/health-data/{created['id']}",
        headers=auth_headers,
    )
    assert deleted.status_code == 204
    assert client.get(f"{API_PREFIX}/alerts", headers=auth_headers).json()["total"] == 0


@pytest.mark.case_id("1-09")
def test_1_09_alert_failure_rolls_back_health_data(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    with patch(
        "app.services.health_data_service.AlertService.sync_health_data_alert",
        side_effect=RuntimeError("alert storage failed"),
    ):
        with pytest.raises(RuntimeError):
            client.post(
                f"{API_PREFIX}/health-data",
                headers=auth_headers,
                json={
                    "data_type": "weight",
                    "value": 65,
                    "unit": "kg",
                    "record_time": datetime.now(timezone.utc).isoformat(),
                },
            )

    listed = client.get(f"{API_PREFIX}/health-data", headers=auth_headers)
    assert listed.json()["total"] == 0


@pytest.mark.case_id("1-10")
def test_1_10_dashboard_insight_is_cached_until_data_changes(
    client: TestClient,
    week_health_data: dict[str, str],
) -> None:
    first = client.post(
        f"{API_PREFIX}/dashboard/insights?days=7",
        headers=week_health_data,
    )
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["summary"]
    assert len(first_body["metrics"]) >= 3
    assert {item["data_type"] for item in first_body["metrics"]} >= {
        "weight",
        "heart_rate",
        "sleep_hours",
        "steps",
    }

    with patch(
        "app.services.health_insight_service.LLMService.chat_completion",
        new=AsyncMock(side_effect=AssertionError("cached insight should be reused")),
    ):
        cached = client.post(
            f"{API_PREFIX}/dashboard/insights?days=7",
            headers=week_health_data,
        )
    assert cached.status_code == 200, cached.text
    assert cached.json()["id"] == first_body["id"]

    created = client.post(
        f"{API_PREFIX}/health-data",
        headers=week_health_data,
        json={
            "data_type": "steps",
            "value": 9500,
            "unit": "步",
            "record_time": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert created.status_code == 201

    refreshed = client.post(
        f"{API_PREFIX}/dashboard/insights?days=7",
        headers=week_health_data,
    )
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["id"] != first_body["id"]


@pytest.mark.case_id("1-11")
def test_1_11_dashboard_insight_cannot_downgrade_rule_alert(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    created = client.post(
        f"{API_PREFIX}/health-data",
        headers=auth_headers,
        json={
            "data_type": "blood_pressure_systolic",
            "value": 150,
            "unit": "mmHg",
            "record_time": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert created.status_code == 201

    raw = """{
      "summary": "整体正常",
      "metrics": [
        {
          "data_type": "blood_pressure_systolic",
          "trend": "stable",
          "status": "stable",
          "analysis": "无需关注"
        }
      ]
    }"""
    with patch(
        "app.services.health_insight_service.LLMService.chat_completion",
        new=AsyncMock(return_value=raw),
    ):
        response = client.post(
            f"{API_PREFIX}/dashboard/insights?days=7",
            headers=auth_headers,
        )

    assert response.status_code == 200, response.text
    metric = response.json()["metrics"][0]
    assert metric["status"] == "attention"
