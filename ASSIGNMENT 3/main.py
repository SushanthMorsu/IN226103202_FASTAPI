from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

app = FastAPI()

products = [
    {"id": 1, "name": "Wireless Mouse", "price": 499, "category": "Electronics", "in_stock": True},
    {"id": 2, "name": "Notebook", "price": 99, "category": "Stationery", "in_stock": True},
    {"id": 3, "name": "USB Hub", "price": 799, "category": "Electronics", "in_stock": False},
    {"id": 4, "name": "Pen Set", "price": 49, "category": "Stationery", "in_stock": True},
]


def find_product(product_id: int) -> Optional[dict]:
    return next((product for product in products if product["id"] == product_id), None)


def product_exists(name: str) -> bool:
    return any(product["name"].lower() == name.lower() for product in products)


class NewProduct(BaseModel):
    name: str = Field(..., min_length=1)
    price: int = Field(..., ge=0)
    category: str = Field(..., min_length=1)
    in_stock: bool = True


@app.get("/products")
def get_products():
    return {"products": products, "total": len(products)}


@app.get("/products/audit")
def get_products_audit():
    in_stock_list = [product for product in products if product["in_stock"]]
    out_of_stock_names = [product["name"] for product in products if not product["in_stock"]]
    total_stock_value = sum(product["price"] * 10 for product in in_stock_list)
    most_expensive = max(products, key=lambda product: product["price"]) if products else None

    return {
        "total_products": len(products),
        "in_stock_count": len(in_stock_list),
        "out_of_stock_names": out_of_stock_names,
        "total_stock_value": total_stock_value,
        "most_expensive": {
            "name": most_expensive["name"],
            "price": most_expensive["price"],
        } if most_expensive else None,
    }


@app.post("/products", status_code=status.HTTP_201_CREATED)
def add_product(new_product: NewProduct):
    if product_exists(new_product.name):
        raise HTTPException(status_code=400, detail="Product already exists")

    next_id = max((product["id"] for product in products), default=0) + 1
    product = {
        "id": next_id,
        "name": new_product.name,
        "price": new_product.price,
        "category": new_product.category,
        "in_stock": new_product.in_stock,
    }
    products.append(product)
    return {"message": "Product added", "product": product}


@app.put("/products/discount")
def apply_discount(
    category: str = Query(..., description="Category to discount"),
    discount_percent: int = Query(..., ge=1, le=99, description="Discount percentage"),
):
    updated_products = []
    for product in products:
        if product["category"].lower() == category.lower():
            product["price"] = int(product["price"] * (1 - discount_percent / 100))
            updated_products.append(product)

    if not updated_products:
        return {"message": f"No products found in category: {category}"}

    return {
        "message": f"{discount_percent}% discount applied to {category}",
        "updated_count": len(updated_products),
        "updated_products": updated_products,
    }


@app.put("/products/{product_id}")
def update_product(
    product_id: int,
    response: Response,
    price: Optional[int] = None,
    in_stock: Optional[bool] = None,
):
    product = find_product(product_id)
    if not product:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"error": "Product not found"}

    if price is not None:
        product["price"] = price
    if in_stock is not None:
        product["in_stock"] = in_stock

    return {"message": "Product updated", "product": product}


@app.get("/products/{product_id}")
def get_product(product_id: int, response: Response):
    product = find_product(product_id)
    if not product:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"error": "Product not found"}
    return product


@app.delete("/products/{product_id}")
def delete_product(product_id: int, response: Response):
    product = find_product(product_id)
    if not product:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"error": "Product not found"}

    products.remove(product)
    return {"message": f"Product '{product['name']}' deleted"}
