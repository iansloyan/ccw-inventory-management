from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

class RestockRecommendation(BaseModel):
    sku: str
    name: str
    category: str
    warehouse: str
    current_quantity: int
    reorder_point: int
    deficit: int
    recommended_quantity: int
    unit_cost: float
    line_cost: float
    priority_score: float
    stock_status: str
    has_demand_forecast: bool
    demand_trend: Optional[str] = None
    has_backlog: bool
    backlog_shortage: int

class RestockSummary(BaseModel):
    total_candidates: int
    items_funded: int
    items_unfunded: int
    budget_utilization: float
    categories_covered: List[str]
    warehouses_covered: List[str]

class RestockResponse(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    items_count: int
    recommendations: List[RestockRecommendation]
    skipped_items: List[RestockRecommendation]
    summary: RestockSummary

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

def _calc_stock_deficit_score(item: dict) -> float:
    qty = item["quantity_on_hand"]
    rp = item["reorder_point"]
    if rp == 0:
        return 0
    if qty <= rp:
        return min(100, ((rp - qty) / rp) * 100)
    return max(0, 30 - ((qty - rp) / (rp * 0.5)) * 30)


def _calc_demand_score(forecast: Optional[dict]) -> float:
    if not forecast:
        return 30
    trend = forecast.get("trend", "stable")
    current = forecast.get("current_demand", 0)
    forecasted = forecast.get("forecasted_demand", 0)
    if trend == "increasing" and current > 0:
        return min(100, 50 + ((forecasted - current) / current) * 100)
    if trend == "stable":
        return 30
    if trend == "decreasing" and current > 0:
        return max(0, 15 - ((current - forecasted) / current) * 30)
    return 30


def _calc_backlog_score(backlog_entry: Optional[dict]) -> float:
    if not backlog_entry:
        return 0
    needed = backlog_entry.get("quantity_needed", 0)
    available = backlog_entry.get("quantity_available", 0)
    if needed == 0:
        return 0
    shortage = max(0, needed - available)
    base = (shortage / needed) * 100
    priority = backlog_entry.get("priority", "medium")
    multiplier = 1.5 if priority == "high" else (0.7 if priority == "low" else 1.0)
    return min(100, base * multiplier)


import math

def _calc_order_quantity(item: dict, forecast: Optional[dict], backlog_entry: Optional[dict]) -> int:
    base_qty = max(0, item["reorder_point"] - item["quantity_on_hand"])
    demand_boost = 0
    if forecast and forecast.get("trend") == "increasing" and base_qty > 0:
        demand_boost = math.ceil(base_qty * 0.25)
    backlog_fill = 0
    if backlog_entry:
        backlog_fill = max(0, backlog_entry.get("quantity_needed", 0) - backlog_entry.get("quantity_available", 0))
    return base_qty + demand_boost + backlog_fill


@app.get("/api/restock/recommendations", response_model=RestockResponse)
def get_restock_recommendations(
    budget: float,
    warehouse: Optional[str] = "all",
    category: Optional[str] = "all"
):
    if budget <= 0:
        raise HTTPException(status_code=422, detail="Budget must be greater than zero")

    filtered = apply_filters(inventory_items, warehouse, category)

    forecast_by_sku = {f["item_sku"]: f for f in demand_forecasts}
    forecast_by_name = {f["item_name"].lower(): f for f in demand_forecasts}
    backlog_by_sku = {b["item_sku"]: b for b in backlog_items}
    backlog_by_name = {b["item_name"].lower(): b for b in backlog_items}

    scored = []
    for item in filtered:
        if item["quantity_on_hand"] > item["reorder_point"] * 1.5:
            continue

        forecast = forecast_by_sku.get(item["sku"]) or forecast_by_name.get(item["name"].lower())
        backlog = backlog_by_sku.get(item["sku"]) or backlog_by_name.get(item["name"].lower())

        stock_score = _calc_stock_deficit_score(item)
        demand_score = _calc_demand_score(forecast)
        backlog_score = _calc_backlog_score(backlog)
        priority = stock_score * 0.50 + demand_score * 0.30 + backlog_score * 0.20

        order_qty = _calc_order_quantity(item, forecast, backlog)
        if order_qty <= 0:
            continue

        deficit = max(0, item["reorder_point"] - item["quantity_on_hand"])
        qty = item["quantity_on_hand"]
        rp = item["reorder_point"]
        if qty <= rp * 0.5:
            stock_status = "critical"
        elif qty <= rp:
            stock_status = "low"
        else:
            stock_status = "adequate"

        backlog_shortage = 0
        if backlog:
            backlog_shortage = max(0, backlog.get("quantity_needed", 0) - backlog.get("quantity_available", 0))

        scored.append({
            "sku": item["sku"],
            "name": item["name"],
            "category": item["category"],
            "warehouse": item["warehouse"],
            "current_quantity": qty,
            "reorder_point": rp,
            "deficit": deficit,
            "recommended_quantity": order_qty,
            "unit_cost": item["unit_cost"],
            "line_cost": round(order_qty * item["unit_cost"], 2),
            "priority_score": round(priority, 2),
            "stock_status": stock_status,
            "has_demand_forecast": forecast is not None,
            "demand_trend": forecast.get("trend") if forecast else None,
            "has_backlog": backlog is not None,
            "backlog_shortage": backlog_shortage,
        })

    scored.sort(key=lambda x: (-x["priority_score"], -x["deficit"], x["unit_cost"]))

    funded = []
    skipped = []
    remaining = budget

    for item in scored:
        if item["line_cost"] <= remaining:
            funded.append(item)
            remaining -= item["line_cost"]
        elif item["unit_cost"] <= remaining:
            affordable_qty = int(remaining // item["unit_cost"])
            partial = {**item, "recommended_quantity": affordable_qty, "line_cost": round(affordable_qty * item["unit_cost"], 2)}
            funded.append(partial)
            remaining -= partial["line_cost"]
        else:
            skipped.append(item)

    total_cost = round(budget - remaining, 2)

    return {
        "budget": budget,
        "total_cost": total_cost,
        "remaining_budget": round(remaining, 2),
        "items_count": len(funded),
        "recommendations": funded,
        "skipped_items": skipped,
        "summary": {
            "total_candidates": len(scored),
            "items_funded": len(funded),
            "items_unfunded": len(skipped),
            "budget_utilization": round((total_cost / budget) * 100, 2) if budget > 0 else 0,
            "categories_covered": list(set(r["category"] for r in funded)),
            "warehouses_covered": list(set(r["warehouse"] for r in funded)),
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
