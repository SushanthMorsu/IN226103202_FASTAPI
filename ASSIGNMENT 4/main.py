from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI(title="FastAPI Cart System", version="1.0.0")

# ============================================================================
# PRODUCT DATABASE
# ============================================================================
PRODUCTS = {
    1: {"name": "Wireless Mouse", "price": 499, "in_stock": True},
    2: {"name": "Notebook", "price": 99, "in_stock": True},
    3: {"name": "USB Hub", "price": 199, "in_stock": False},
    4: {"name": "Pen Set", "price": 49, "in_stock": True},
}

# ============================================================================
# IN-MEMORY STORAGE
# ============================================================================
cart: List[dict] = []
orders: List[dict] = []
order_id_counter = 0

# ============================================================================
# PYDANTIC MODELS
# ============================================================================
class CartItemResponse(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: int
    subtotal: int

class AddToCartResponse(BaseModel):
    message: str
    cart_item: CartItemResponse

class CartResponse(BaseModel):
    items: Optional[List[dict]] = None
    item_count: Optional[int] = None
    grand_total: Optional[int] = None
    message: Optional[str] = None

class CheckoutRequest(BaseModel):
    customer_name: str
    delivery_address: str

class OrderResponse(BaseModel):
    order_id: int
    customer_name: str
    delivery_address: str
    product: str
    quantity: int
    unit_price: int
    total_price: int

class CheckoutResponse(BaseModel):
    message: str
    orders_placed: List[OrderResponse]
    grand_total: int

class OrdersListResponse(BaseModel):
    orders: List[OrderResponse]
    total_orders: int

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
def calculate_subtotal(product_price: int, quantity: int) -> int:
    """Calculate subtotal for a cart item"""
    return product_price * quantity

def calculate_grand_total(cart_items: List[dict]) -> int:
    """Calculate total price of all items in cart"""
    return sum(item["subtotal"] for item in cart_items)

# ============================================================================
# ENDPOINTS
# ============================================================================

@app.post("/cart/add", response_model=AddToCartResponse)
async def add_to_cart(product_id: int = Query(...), quantity: int = Query(1)):
    """Add an item to the cart or update quantity if already exists"""
    
    # Validate product exists
    if product_id not in PRODUCTS:
        raise HTTPException(
            status_code=404,
            detail=f"Product with ID {product_id} not found"
        )
    
    product = PRODUCTS[product_id]
    
    # Check if product is in stock
    if not product["in_stock"]:
        raise HTTPException(
            status_code=400,
            detail=f"{product['name']} is out of stock"
        )
    
    # Check if product already in cart
    for item in cart:
        if item["product_id"] == product_id:
            # Update existing item
            item["quantity"] += quantity
            item["subtotal"] = calculate_subtotal(product["price"], item["quantity"])
            return AddToCartResponse(
                message="Cart updated",
                cart_item=CartItemResponse(**item)
            )
    
    # Add new item to cart
    subtotal = calculate_subtotal(product["price"], quantity)
    new_item = {
        "product_id": product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "unit_price": product["price"],
        "subtotal": subtotal
    }
    cart.append(new_item)
    
    return AddToCartResponse(
        message="Added to cart",
        cart_item=CartItemResponse(**new_item)
    )

@app.get("/cart", response_model=CartResponse)
async def view_cart():
    """View the current cart"""
    
    if not cart:
        return CartResponse(message="Cart is empty")
    
    grand_total = calculate_grand_total(cart)
    
    return CartResponse(
        items=cart,
        item_count=len(cart),
        grand_total=grand_total
    )

@app.delete("/cart/{product_id}")
async def remove_from_cart(product_id: int):
    """Remove an item from the cart"""
    
    global cart
    
    # Find and remove the item
    original_length = len(cart)
    cart = [item for item in cart if item["product_id"] != product_id]
    
    if len(cart) == original_length:
        raise HTTPException(
            status_code=404,
            detail=f"Product ID {product_id} not found in cart"
        )
    
    return {
        "message": f"Product {product_id} removed from cart",
        "cart": cart if cart else "Cart is now empty"
    }

@app.post("/cart/checkout", response_model=CheckoutResponse)
async def checkout(request: CheckoutRequest):
    """Checkout and place orders"""
    
    global order_id_counter, cart, orders
    
    # Check if cart is empty
    if not cart:
        raise HTTPException(
            status_code=400,
            detail="Cart is empty — add items first"
        )
    
    # Create orders for each cart item
    orders_placed = []
    grand_total = calculate_grand_total(cart)
    
    for item in cart:
        order_id_counter += 1
        order = {
            "order_id": order_id_counter,
            "customer_name": request.customer_name,
            "delivery_address": request.delivery_address,
            "product": item["product_name"],
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
            "total_price": item["subtotal"]
        }
        orders.append(order)
        orders_placed.append(OrderResponse(**order))
    
    # Clear the cart
    cart = []
    
    return CheckoutResponse(
        message="Checkout successful",
        orders_placed=orders_placed,
        grand_total=grand_total
    )

@app.get("/orders", response_model=OrdersListResponse)
async def get_orders():
    """Get all orders placed"""
    
    return OrdersListResponse(
        orders=[OrderResponse(**order) for order in orders],
        total_orders=len(orders)
    )

@app.get("/")
async def root():
    """Root endpoint with API documentation"""
    return {
        "message": "FastAPI Cart System",
        "endpoints": {
            "POST /cart/add": "Add item to cart (query params: product_id, quantity)",
            "GET /cart": "View current cart",
            "DELETE /cart/{product_id}": "Remove item from cart",
            "POST /cart/checkout": "Checkout cart (body: customer_name, delivery_address)",
            "GET /orders": "View all orders",
            "GET /docs": "Swagger UI"
        }
    }
