from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
import uuid
from pymongo import MongoClient
import asyncio
import json
from datetime import datetime
from enum import Enum

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL')
client = MongoClient(mongo_url)
db = client['delivery_app']

# Collections
restaurants_collection = db['restaurants']
products_collection = db['products']
orders_collection = db['orders']
users_collection = db['users']

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if user_id:
            self.user_connections[user_id] = websocket

    def disconnect(self, websocket: WebSocket, user_id: str = None):
        self.active_connections.remove(websocket)
        if user_id and user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_personal_message(self, message: str, user_id: str):
        if user_id in self.user_connections:
            await self.user_connections[user_id].send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# Enums
class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    READY = "ready"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

# Pydantic models
class Restaurant(BaseModel):
    id: str = None
    name: str
    description: str
    image_url: str
    cuisine_type: str
    rating: float
    delivery_time: str
    delivery_fee: float
    min_order: float
    address: str
    phone: str
    is_open: bool = True

class Product(BaseModel):
    id: str = None
    restaurant_id: str
    name: str
    description: str
    price: float
    image_url: str
    category: str
    is_available: bool = True

class OrderItem(BaseModel):
    product_id: str
    product_name: str
    price: float
    quantity: int

class Order(BaseModel):
    id: str = None
    user_id: str
    restaurant_id: str
    restaurant_name: str
    items: List[OrderItem]
    total_amount: float
    delivery_address: str
    phone: str
    status: OrderStatus = OrderStatus.PENDING
    created_at: datetime = None
    estimated_delivery: str = "30-45 min"

class User(BaseModel):
    id: str = None
    name: str
    email: str
    phone: str
    address: str

# API Routes
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "delivery_app"}

# Restaurant endpoints
@app.get("/api/restaurants", response_model=List[Restaurant])
async def get_restaurants():
    restaurants = list(restaurants_collection.find())
    for restaurant in restaurants:
        restaurant['id'] = restaurant.get('_id', str(uuid.uuid4()))
        if '_id' in restaurant:
            del restaurant['_id']
    return restaurants

@app.post("/api/restaurants", response_model=Restaurant)
async def create_restaurant(restaurant: Restaurant):
    restaurant.id = str(uuid.uuid4())
    restaurant_dict = restaurant.dict()
    restaurant_dict['_id'] = restaurant.id
    restaurants_collection.insert_one(restaurant_dict)
    return restaurant

@app.get("/api/restaurants/{restaurant_id}/products", response_model=List[Product])
async def get_restaurant_products(restaurant_id: str):
    products = list(products_collection.find({"restaurant_id": restaurant_id}))
    for product in products:
        product['id'] = product.get('_id', str(uuid.uuid4()))
        if '_id' in product:
            del product['_id']
    return products

# Product endpoints
@app.post("/api/products", response_model=Product)
async def create_product(product: Product):
    product.id = str(uuid.uuid4())
    product_dict = product.dict()
    product_dict['_id'] = product.id
    products_collection.insert_one(product_dict)
    return product

# User endpoints
@app.post("/api/users", response_model=User)
async def create_user(user: User):
    user.id = str(uuid.uuid4())
    user_dict = user.dict()
    user_dict['_id'] = user.id
    users_collection.insert_one(user_dict)
    return user

# Order endpoints
@app.post("/api/orders", response_model=Order)
async def create_order(order: Order):
    order.id = str(uuid.uuid4())
    order.created_at = datetime.now()
    order_dict = order.dict()
    order_dict['_id'] = order.id
    orders_collection.insert_one(order_dict)
    
    # Send real-time notification
    notification = {
        "type": "new_order",
        "order_id": order.id,
        "message": f"Novo pedido criado: {order.restaurant_name}",
        "status": order.status
    }
    await manager.send_personal_message(json.dumps(notification), order.user_id)
    
    return order

@app.get("/api/orders/{order_id}", response_model=Order)
async def get_order(order_id: str):
    order = orders_collection.find_one({"_id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    order['id'] = order.get('_id')
    if '_id' in order:
        del order['_id']
    return order

@app.get("/api/users/{user_id}/orders", response_model=List[Order])
async def get_user_orders(user_id: str):
    orders = list(orders_collection.find({"user_id": user_id}).sort("created_at", -1))
    for order in orders:
        order['id'] = order.get('_id')
        if '_id' in order:
            del order['_id']
    return orders

@app.put("/api/orders/{order_id}/status")
async def update_order_status(order_id: str, status: OrderStatus):
    result = orders_collection.update_one(
        {"_id": order_id},
        {"$set": {"status": status}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    
    # Get order details for notification
    order = orders_collection.find_one({"_id": order_id})
    if order:
        # Send real-time notification
        status_messages = {
            OrderStatus.CONFIRMED: "Pedido confirmado pelo restaurante!",
            OrderStatus.PREPARING: "Seu pedido está sendo preparado",
            OrderStatus.READY: "Pedido pronto para retirada",
            OrderStatus.OUT_FOR_DELIVERY: "Pedido saiu para entrega",
            OrderStatus.DELIVERED: "Pedido entregue com sucesso!",
            OrderStatus.CANCELLED: "Pedido foi cancelado"
        }
        
        notification = {
            "type": "status_update",
            "order_id": order_id,
            "status": status,
            "message": status_messages.get(status, f"Status atualizado: {status}"),
            "restaurant_name": order.get('restaurant_name')
        }
        await manager.send_personal_message(json.dumps(notification), order.get('user_id'))
    
    return {"message": "Status atualizado com sucesso"}

# WebSocket endpoint for real-time notifications
@app.websocket("/api/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)

# Seed data endpoint (for development)
@app.post("/api/seed-data")
async def seed_data():
    # Clear existing data
    restaurants_collection.delete_many({})
    products_collection.delete_many({})
    
    # Sample restaurants
    restaurants = [
        {
            "_id": "rest1",
            "name": "Burger Palace",
            "description": "Os melhores hambúrguers da cidade",
            "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwyfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "cuisine_type": "Hambúrgueria",
            "rating": 4.5,
            "delivery_time": "25-35 min",
            "delivery_fee": 5.99,
            "min_order": 20.00,
            "address": "Rua das Flores, 123",
            "phone": "(11) 99999-9999",
            "is_open": True
        },
        {
            "_id": "rest2", 
            "name": "Pizza Express",
            "description": "Pizzas tradicionais e especiais",
            "image_url": "https://images.unsplash.com/photo-1556742393-d75f468bfcb0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MXwxfHNlYXJjaHwxfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "cuisine_type": "Pizzaria",
            "rating": 4.7,
            "delivery_time": "30-40 min",
            "delivery_fee": 4.99,
            "min_order": 25.00,
            "address": "Av. Principal, 456",
            "phone": "(11) 88888-8888",
            "is_open": True
        },
        {
            "_id": "rest3",
            "name": "Sushi House",
            "description": "Culinária japonesa autêntica",
            "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwzfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "cuisine_type": "Japonesa",
            "rating": 4.8,
            "delivery_time": "35-45 min", 
            "delivery_fee": 7.99,
            "min_order": 30.00,
            "address": "Rua dos Sakuras, 789",
            "phone": "(11) 77777-7777",
            "is_open": True
        }
    ]
    
    # Sample products
    products = [
        # Burger Palace products
        {
            "_id": "prod1",
            "restaurant_id": "rest1",
            "name": "X-Bacon",
            "description": "Hambúrguer com bacon, queijo, alface, tomate",
            "price": 18.90,
            "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwzfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "category": "Hambúrgueres",
            "is_available": True
        },
        {
            "_id": "prod2",
            "restaurant_id": "rest1",
            "name": "X-Tudo",
            "description": "Hambúrguer completo com bacon, ovo, queijo, salada",
            "price": 22.90,
            "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwzfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "category": "Hambúrgueres",
            "is_available": True
        },
        # Pizza Express products
        {
            "_id": "prod3",
            "restaurant_id": "rest2",
            "name": "Pizza Margherita",
            "description": "Molho de tomate, mozzarella, manjericão fresco",
            "price": 35.90,
            "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwzfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "category": "Pizzas",
            "is_available": True
        },
        {
            "_id": "prod4",
            "restaurant_id": "rest2",
            "name": "Pizza Pepperoni",
            "description": "Molho de tomate, mozzarella, pepperoni",
            "price": 39.90,
            "image_url": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDQ2NDJ8MHwxfHNlYXJjaHwzfHxyZXN0YXVyYW50fGVufDB8fHx8MTc1NDUxODkwNHww&ixlib=rb-4.1.0&q=85",
            "category": "Pizzas",
            "is_available": True
        }
    ]
    
    restaurants_collection.insert_many(restaurants)
    products_collection.insert_many(products)
    
    return {"message": "Dados de exemplo inseridos com sucesso"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)