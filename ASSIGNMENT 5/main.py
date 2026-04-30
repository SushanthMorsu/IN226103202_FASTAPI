from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI()

products = [
    {"product_id": 1, "name": "Wireless Mouse", "category": "Electronics", "price": 499},
    {"product_id": 2, "name": "USB Hub", "category": "Electronics", "price": 799},
    {"product_id": 3, "name": "Notebook", "category": "Stationery", "price": 99},
    {"product_id": 4, "name": "Pen Set", "category": "Stationery", "price": 49},
]

orders: List[dict] = []


class OrderCreate(BaseModel):
    customer_name: str
    product_id: int
    quantity: int = 1


@app.get("/products/search")
def search_products(keyword: str = Query(..., min_length=1)):
    results = [p for p in products if keyword.lower() in p["name"].lower()]
    if not results:
        return {"message": f"No products found for: {keyword}"}
    return {"keyword": keyword, "total_found": len(results), "products": results}


@app.get("/products/sort")
def sort_products(
    sort_by: str = Query("price"),
    order: str = Query("asc"),
):
    sort_by = sort_by.lower()
    order = order.lower()
    if sort_by not in {"price", "name"}:
        raise HTTPException(status_code=400, detail="sort_by must be 'price' or 'name'")
    if order not in {"asc", "desc"}:
        raise HTTPException(status_code=400, detail="order must be 'asc' or 'desc'")
    result = sorted(products, key=lambda p: p[sort_by], reverse=(order == "desc"))
    return {"sort_by": sort_by, "order": order, "products": result}


@app.get("/products/page")
def paginate_products(
    page: int = Query(1, ge=1),
    limit: int = Query(2, ge=1),
):
    total = len(products)
    total_pages = -(-total // limit)
    start = (page - 1) * limit
    paged_products = products[start : start + limit]
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "products": paged_products,
    }


@app.get("/products/sort-by-category")
def sort_products_by_category():
    result = sorted(products, key=lambda p: (p["category"].lower(), p["price"]))
    return {"products": result, "total": len(result)}


@app.get("/products/browse")
def browse_products(
    keyword: Optional[str] = Query(None),
    sort_by: str = Query("price"),
    order: str = Query("asc"),
    page: int = Query(1, ge=1),
    limit: int = Query(4, ge=1, le=20),
):
    source = products
    if keyword:
        source = [p for p in source if keyword.lower() in p["name"].lower()]

    sort_by = sort_by.lower()
    order = order.lower()
    if sort_by not in {"price", "name"}:
        raise HTTPException(status_code=400, detail="sort_by must be 'price' or 'name'")
    if order not in {"asc", "desc"}:
        raise HTTPException(status_code=400, detail="order must be 'asc' or 'desc'")

    sorted_products = sorted(source, key=lambda p: p[sort_by], reverse=(order == "desc"))
    total_found = len(sorted_products)
    total_pages = -(-total_found // limit) if total_found else 0
    start = (page - 1) * limit
    paged_products = sorted_products[start : start + limit]

    return {
        "keyword": keyword,
        "sort_by": sort_by,
        "order": order,
        "page": page,
        "limit": limit,
        "total_found": total_found,
        "total_pages": total_pages,
        "products": paged_products,
    }


@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = next((p for p in products if p["product_id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/orders")
def create_order(order_data: OrderCreate):
    product = next((p for p in products if p["product_id"] == order_data.product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    order_id = len(orders) + 1
    order = {
        "order_id": order_id,
        "customer_name": order_data.customer_name,
        "product_id": product["product_id"],
        "product_name": product["name"],
        "quantity": order_data.quantity,
        "unit_price": product["price"],
        "total_price": product["price"] * order_data.quantity,
    }
    orders.append(order)
    return order


@app.get("/orders/search")
def search_orders(customer_name: str = Query(..., min_length=1)):
    results = [o for o in orders if customer_name.lower() in o["customer_name"].lower()]
    if not results:
        return {"message": f"No orders found for: {customer_name}"}
    return {"customer_name": customer_name, "total_found": len(results), "orders": results}


@app.get("/orders/page")
def paginate_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(3, ge=1, le=20),
):
    total = len(orders)
    total_pages = -(-total // limit) if total else 0
    start = (page - 1) * limit
    paged_orders = orders[start : start + limit]
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "orders": paged_orders,
    }
