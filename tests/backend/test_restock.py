"""
Tests for restock recommendations API endpoint.
"""
import pytest


class TestRestockEndpoints:
    """Test suite for restock recommendation endpoint."""

    def test_get_recommendations_valid_budget(self, client):
        """Test getting recommendations with a valid budget."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)
        assert data["budget"] == 5000.0
        assert data["total_cost"] >= 0
        assert data["remaining_budget"] >= 0
        assert data["items_count"] >= 0
        assert isinstance(data["recommendations"], list)
        assert isinstance(data["skipped_items"], list)
        assert isinstance(data["summary"], dict)

    def test_zero_budget_returns_422(self, client):
        """Test that zero budget returns validation error."""
        response = client.get("/api/restock/recommendations?budget=0")
        assert response.status_code == 422

        data = response.json()
        assert "detail" in data

    def test_negative_budget_returns_422(self, client):
        """Test that negative budget returns validation error."""
        response = client.get("/api/restock/recommendations?budget=-100")
        assert response.status_code == 422

        data = response.json()
        assert "detail" in data

    def test_missing_budget_returns_422(self, client):
        """Test that missing budget parameter returns validation error."""
        response = client.get("/api/restock/recommendations")
        assert response.status_code == 422

    def test_very_small_budget(self, client):
        """Test budget too small for any single unit."""
        response = client.get("/api/restock/recommendations?budget=1")
        assert response.status_code == 200

        data = response.json()
        assert data["items_count"] == 0
        assert len(data["recommendations"]) == 0
        assert data["remaining_budget"] == 1.0

    def test_large_budget_funds_all_candidates(self, client):
        """Test that a large budget funds all restocking candidates."""
        response = client.get("/api/restock/recommendations?budget=500000")
        assert response.status_code == 200

        data = response.json()
        assert len(data["skipped_items"]) == 0
        assert data["summary"]["items_unfunded"] == 0
        assert data["summary"]["items_funded"] == data["summary"]["total_candidates"]

    def test_recommendation_structure(self, client):
        """Test that recommendation items have all required fields."""
        response = client.get("/api/restock/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        required_fields = [
            "sku", "name", "category", "warehouse",
            "current_quantity", "reorder_point", "deficit",
            "recommended_quantity", "unit_cost", "line_cost",
            "priority_score", "stock_status",
            "has_demand_forecast", "demand_trend",
            "has_backlog", "backlog_shortage"
        ]

        for item in data["recommendations"]:
            for field in required_fields:
                assert field in item, f"Missing field: {field}"

    def test_priority_ordering(self, client):
        """Test that recommendations are sorted by priority score descending."""
        response = client.get("/api/restock/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        recs = data["recommendations"]
        if len(recs) > 1:
            for i in range(len(recs) - 1):
                assert recs[i]["priority_score"] >= recs[i + 1]["priority_score"]

    def test_budget_utilization_within_bounds(self, client):
        """Test that budget utilization is between 0 and 100."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        utilization = data["summary"]["budget_utilization"]
        assert 0 <= utilization <= 100

    def test_total_cost_matches_line_costs(self, client):
        """Test that total_cost equals sum of funded line_costs."""
        response = client.get("/api/restock/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        sum_line_costs = sum(r["line_cost"] for r in data["recommendations"])
        assert abs(data["total_cost"] - sum_line_costs) < 0.01

    def test_remaining_budget_is_correct(self, client):
        """Test that budget = total_cost + remaining_budget."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert abs(data["budget"] - data["total_cost"] - data["remaining_budget"]) < 0.01

    def test_total_cost_does_not_exceed_budget(self, client):
        """Test that total cost never exceeds the budget."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert data["total_cost"] <= data["budget"]

    def test_warehouse_filter(self, client):
        """Test filtering recommendations by warehouse."""
        response = client.get("/api/restock/recommendations?budget=50000&warehouse=Tokyo")
        assert response.status_code == 200

        data = response.json()
        for item in data["recommendations"]:
            assert item["warehouse"] == "Tokyo"
        for item in data["skipped_items"]:
            assert item["warehouse"] == "Tokyo"

    def test_category_filter(self, client):
        """Test filtering recommendations by category."""
        response = client.get("/api/restock/recommendations?budget=50000&category=Power Supplies")
        assert response.status_code == 200

        data = response.json()
        for item in data["recommendations"]:
            assert item["category"].lower() == "power supplies"

    def test_stock_status_values(self, client):
        """Test that stock_status has valid values."""
        response = client.get("/api/restock/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        valid_statuses = ["critical", "low", "adequate"]
        for item in data["recommendations"] + data["skipped_items"]:
            assert item["stock_status"] in valid_statuses

    def test_numeric_field_types(self, client):
        """Test that numeric fields have correct types."""
        response = client.get("/api/restock/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        for item in data["recommendations"]:
            assert isinstance(item["current_quantity"], int)
            assert isinstance(item["reorder_point"], int)
            assert isinstance(item["deficit"], int)
            assert isinstance(item["recommended_quantity"], int)
            assert isinstance(item["unit_cost"], (int, float))
            assert isinstance(item["line_cost"], (int, float))
            assert isinstance(item["priority_score"], (int, float))
            assert item["recommended_quantity"] > 0
            assert item["deficit"] >= 0

    def test_summary_structure(self, client):
        """Test that summary has all required fields."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        summary = response.json()["summary"]
        assert "total_candidates" in summary
        assert "items_funded" in summary
        assert "items_unfunded" in summary
        assert "budget_utilization" in summary
        assert "categories_covered" in summary
        assert "warehouses_covered" in summary
        assert isinstance(summary["categories_covered"], list)
        assert isinstance(summary["warehouses_covered"], list)

    def test_items_count_matches_recommendations(self, client):
        """Test that items_count matches length of recommendations list."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        assert data["items_count"] == len(data["recommendations"])

    def test_candidates_equal_funded_plus_unfunded(self, client):
        """Test that total_candidates = items_funded + items_unfunded."""
        response = client.get("/api/restock/recommendations?budget=5000")
        assert response.status_code == 200

        summary = response.json()["summary"]
        assert summary["total_candidates"] == summary["items_funded"] + summary["items_unfunded"]
