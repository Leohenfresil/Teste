#!/usr/bin/env python3
"""
WebSocket Testing for Delivery App
Tests real-time notifications functionality
"""

import asyncio
import websockets
import json
import requests
import time

# Backend URL from environment
BACKEND_URL = "https://f4b650b7-12c5-4647-a33c-19a69e9cd7cd.preview.emergentagent.com/api"
WS_URL = "wss://f4b650b7-12c5-4647-a33c-19a69e9cd7cd.preview.emergentagent.com/api/ws"

async def test_websocket_notifications():
    """Test WebSocket real-time notifications"""
    print("🔌 Testing WebSocket Real-time Notifications")
    print("=" * 50)
    
    # First create a user and order via REST API
    session = requests.Session()
    
    # Create user
    user_data = {
        "name": "Carlos WebSocket Test",
        "email": "carlos.ws@test.com", 
        "phone": "(11) 95555-5555",
        "address": "Rua WebSocket, 999"
    }
    
    user_response = session.post(f"{BACKEND_URL}/users", json=user_data, timeout=10)
    if user_response.status_code != 200:
        print("❌ Failed to create test user")
        return False
        
    user_id = user_response.json()["id"]
    print(f"✅ Created test user: {user_id}")
    
    # Create order
    order_data = {
        "user_id": user_id,
        "restaurant_id": "rest1",
        "restaurant_name": "Burger Palace",
        "items": [
            {
                "product_id": "prod1",
                "product_name": "X-Bacon",
                "price": 18.90,
                "quantity": 1
            }
        ],
        "total_amount": 18.90,
        "delivery_address": "Rua WebSocket, 999",
        "phone": "(11) 95555-5555"
    }
    
    order_response = session.post(f"{BACKEND_URL}/orders", json=order_data, timeout=10)
    if order_response.status_code != 200:
        print("❌ Failed to create test order")
        return False
        
    order_id = order_response.json()["id"]
    print(f"✅ Created test order: {order_id}")
    
    # Test WebSocket connection and notifications
    try:
        # Connect to WebSocket
        ws_uri = f"{WS_URL}/{user_id}"
        print(f"🔗 Connecting to WebSocket: {ws_uri}")
        
        async with websockets.connect(ws_uri, timeout=10) as websocket:
            print("✅ WebSocket connected successfully")
            
            # Update order status to trigger notification
            print("📤 Updating order status to trigger notification...")
            status_response = session.put(f"{BACKEND_URL}/orders/{order_id}/status?status=confirmed", timeout=10)
            
            if status_response.status_code != 200:
                print("❌ Failed to update order status")
                return False
                
            print("✅ Order status updated to 'confirmed'")
            
            # Wait for WebSocket notification
            print("⏳ Waiting for WebSocket notification...")
            try:
                # Wait up to 5 seconds for a message
                message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                notification = json.loads(message)
                
                print(f"📨 Received notification: {notification}")
                
                # Verify notification content
                if (notification.get("type") == "status_update" and 
                    notification.get("order_id") == order_id and
                    notification.get("status") == "confirmed"):
                    print("✅ WebSocket notification received and validated successfully!")
                    return True
                else:
                    print("❌ WebSocket notification content is invalid")
                    return False
                    
            except asyncio.TimeoutError:
                print("❌ No WebSocket notification received within timeout")
                return False
                
    except Exception as e:
        print(f"❌ WebSocket connection failed: {str(e)}")
        return False

async def main():
    """Main test function"""
    success = await test_websocket_notifications()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 WebSocket functionality is working correctly!")
    else:
        print("⚠️ WebSocket functionality has issues")
    
    return success

if __name__ == "__main__":
    result = asyncio.run(main())