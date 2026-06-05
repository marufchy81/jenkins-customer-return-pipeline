"""
Test suite for Customer Return Policy Microservice
Run with: pytest tests/ -v --cov=app --cov-report=xml
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

from app.main import app

client = TestClient(app)


# ── Helpers ────────────────────────────────────────────────────────────────────

def recent(days: int = 5) -> str:
    return (datetime.utcnow() - timedelta(days=days)).isoformat()

def old(days: int = 90) -> str:
    return (datetime.utcnow() - timedelta(days=days)).isoformat()


# ── Health ─────────────────────────────────────────────────────────────────────

class TestHealth:
    def test_health_returns_200(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert "version" in data

    def test_readiness_returns_200(self):
        resp = client.get("/ready")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ready"


# ── Policy ─────────────────────────────────────────────────────────────────────

class TestPolicy:
    def test_get_standard_policy(self):
        resp = client.get("/api/v1/policy/standard")
        assert resp.status_code == 200
        data = resp.json()
        assert data["category"] == "standard"
        assert data["return_window_days"] == 30

    def test_get_electronics_policy(self):
        resp = client.get("/api/v1/policy/electronics")
        assert resp.status_code == 200
        assert resp.json()["return_window_days"] == 15

    def test_get_apparel_policy(self):
        resp = client.get("/api/v1/policy/apparel")
        assert resp.status_code == 200
        assert resp.json()["return_window_days"] == 60

    def test_get_perishable_policy(self):
        resp = client.get("/api/v1/policy/perishable")
        assert resp.status_code == 200
        data = resp.json()
        assert data["return_window_days"] == 0
        assert data["eligible_refund_methods"] == []

    def test_list_all_policies(self):
        resp = client.get("/api/v1/policy/")
        assert resp.status_code == 200
        assert len(resp.json()) == 4

    def test_invalid_category_returns_422(self):
        resp = client.get("/api/v1/policy/furniture")
        assert resp.status_code == 422


# ── Eligibility ────────────────────────────────────────────────────────────────

class TestEligibility:
    def test_eligible_standard_item(self):
        resp = client.post("/api/v1/returns/eligibility", json={
            "order_id": "ORD-001",
            "product_id": "PROD-001",
            "category": "standard",
            "purchase_date": recent(10),
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["eligible"] is True

    def test_ineligible_expired_standard(self):
        resp = client.post("/api/v1/returns/eligibility", json={
            "order_id": "ORD-002",
            "product_id": "PROD-002",
            "category": "standard",
            "purchase_date": old(45),
        })
        assert resp.status_code == 200
        assert resp.json()["eligible"] is False

    def test_perishable_always_ineligible(self):
        resp = client.post("/api/v1/returns/eligibility", json={
            "order_id": "ORD-003",
            "product_id": "PROD-003",
            "category": "perishable",
            "purchase_date": recent(1),
        })
        assert resp.status_code == 200
        assert resp.json()["eligible"] is False

    def test_electronics_within_15_days(self):
        resp = client.post("/api/v1/returns/eligibility", json={
            "order_id": "ORD-004",
            "product_id": "PROD-004",
            "category": "electronics",
            "purchase_date": recent(10),
        })
        assert resp.status_code == 200
        assert resp.json()["eligible"] is True

    def test_electronics_outside_15_days(self):
        resp = client.post("/api/v1/returns/eligibility", json={
            "order_id": "ORD-005",
            "product_id": "PROD-005",
            "category": "electronics",
            "purchase_date": recent(20),
        })
        assert resp.status_code == 200
        assert resp.json()["eligible"] is False


# ── Return Requests ────────────────────────────────────────────────────────────

BASE_RETURN = {
    "order_id": "ORD-100",
    "customer_id": "CUST-999",
    "product_id": "PROD-100",
    "category": "standard",
    "reason": "defective",
    "quantity": 1,
    "order_amount": 100.00,
}

class TestReturnRequests:
    def test_approved_return_within_window(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "purchase_date": recent(10),
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["approved"] is True
        assert data["status"] == "approved"
        assert data["return_id"].startswith("RET-")

    def test_rejected_return_outside_window(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "purchase_date": old(60),
        })
        assert resp.status_code == 201
        assert resp.json()["approved"] is False

    def test_electronics_restocking_fee_applied(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "category": "electronics",
            "reason": "changed_mind",  # not waived
            "purchase_date": recent(5),
            "order_amount": 200.00,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["approved"] is True
        # 15% restocking fee → refund = 170.00
        assert data["estimated_refund_amount"] == pytest.approx(170.00)

    def test_defective_waives_restocking_fee(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "category": "electronics",
            "reason": "defective",
            "purchase_date": recent(5),
            "order_amount": 200.00,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["estimated_refund_amount"] == pytest.approx(200.00)

    def test_perishable_always_rejected(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "category": "perishable",
            "purchase_date": recent(1),
        })
        assert resp.status_code == 201
        assert resp.json()["approved"] is False

    def test_invalid_quantity_returns_422(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "purchase_date": recent(5),
            "quantity": 0,  # invalid
        })
        assert resp.status_code == 422

    def test_multi_quantity_refund_calculation(self):
        resp = client.post("/api/v1/returns/request", json={
            **BASE_RETURN,
            "purchase_date": recent(5),
            "quantity": 3,
            "order_amount": 50.00,
            "reason": "wrong_item",
        })
        assert resp.status_code == 201
        assert resp.json()["estimated_refund_amount"] == pytest.approx(150.00)
