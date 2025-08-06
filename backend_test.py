#!/usr/bin/env python3
"""
Backend API Testing for Delivery App
Tests all backend endpoints with realistic data
"""

import requests
import json
import time
import uuid
from datetime import datetime

# Backend URL from environment
BACKEND_URL = "https://f4b650b7-12c5-4647-a33c-19a69e9cd7cd.preview.emergentagent.com/api"

class DeliveryAppTester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = []
        self.created_user_id = None
        self.created_order_id = None
        
    def log_test(self, test_name, success, message, response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "response_data": response_data
        })
        
    def test_health_check(self):
        """Test health check endpoint"""
        try:
            response = self.session.get(f"{BACKEND_URL}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "ok" and data.get("service") == "delivery_app":
                    self.log_test("Health Check", True, "Service is healthy", data)
                    return True
                else:
                    self.log_test("Health Check", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("Health Check", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Health Check", False, f"Connection error: {str(e)}")
            return False
            
    def test_seed_data(self):
        """Test seed data insertion"""
        try:
            response = self.session.post(f"{BACKEND_URL}/seed-data", timeout=15)
            if response.status_code == 200:
                data = response.json()
                if "sucesso" in data.get("message", "").lower():
                    self.log_test("Seed Data", True, "Sample data inserted successfully", data)
                    return True
                else:
                    self.log_test("Seed Data", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_test("Seed Data", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Seed Data", False, f"Error: {str(e)}")
            return False
            
    def test_get_restaurants(self):
        """Test getting all restaurants"""
        try:
            response = self.session.get(f"{BACKEND_URL}/restaurants", timeout=10)
            if response.status_code == 200:
                restaurants = response.json()
                if isinstance(restaurants, list) and len(restaurants) > 0:
                    # Check if restaurants have required fields
                    first_restaurant = restaurants[0]
                    required_fields = ["id", "name", "description", "cuisine_type", "rating"]
                    missing_fields = [field for field in required_fields if field not in first_restaurant]
                    
                    if not missing_fields:
                        self.log_test("Get Restaurants", True, f"Retrieved {len(restaurants)} restaurants", 
                                    {"count": len(restaurants), "sample": first_restaurant})
                        return True
                    else:
                        self.log_test("Get Restaurants", False, f"Missing fields: {missing_fields}")
                        return False
                else:
                    self.log_test("Get Restaurants", False, "No restaurants found or invalid response format")
                    return False
            else:
                self.log_test("Get Restaurants", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get Restaurants", False, f"Error: {str(e)}")
            return False
            
    def test_create_restaurant(self):
        """Test creating a new restaurant"""
        try:
            new_restaurant = {
                "name": "Restaurante do João",
                "description": "Comida caseira brasileira com muito sabor",
                "image_url": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4",
                "cuisine_type": "Brasileira",
                "rating": 4.3,
                "delivery_time": "20-30 min",
                "delivery_fee": 6.50,
                "min_order": 15.00,
                "address": "Rua das Palmeiras, 456 - Centro",
                "phone": "(11) 98765-4321",
                "is_open": True
            }
            
            response = self.session.post(f"{BACKEND_URL}/restaurants", 
                                       json=new_restaurant, timeout=10)
            if response.status_code == 200:
                created_restaurant = response.json()
                if created_restaurant.get("name") == new_restaurant["name"] and created_restaurant.get("id"):
                    self.log_test("Create Restaurant", True, "Restaurant created successfully", 
                                {"id": created_restaurant["id"], "name": created_restaurant["name"]})
                    return True
                else:
                    self.log_test("Create Restaurant", False, f"Invalid response: {created_restaurant}")
                    return False
            else:
                self.log_test("Create Restaurant", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Create Restaurant", False, f"Error: {str(e)}")
            return False
            
    def test_get_restaurant_products(self):
        """Test getting products for specific restaurants"""
        try:
            # Test with seed data restaurant IDs
            restaurant_ids = ["rest1", "rest2", "rest3"]
            success_count = 0
            
            for restaurant_id in restaurant_ids:
                response = self.session.get(f"{BACKEND_URL}/restaurants/{restaurant_id}/products", timeout=10)
                if response.status_code == 200:
                    products = response.json()
                    if isinstance(products, list):
                        success_count += 1
                        self.log_test(f"Get Products for {restaurant_id}", True, 
                                    f"Retrieved {len(products)} products")
                    else:
                        self.log_test(f"Get Products for {restaurant_id}", False, "Invalid response format")
                else:
                    self.log_test(f"Get Products for {restaurant_id}", False, 
                                f"HTTP {response.status_code}: {response.text}")
                    
            return success_count == len(restaurant_ids)
        except Exception as e:
            self.log_test("Get Restaurant Products", False, f"Error: {str(e)}")
            return False
            
    def test_create_product(self):
        """Test creating a new product"""
        try:
            new_product = {
                "restaurant_id": "rest1",
                "name": "X-Salada Especial",
                "description": "Hambúrguer artesanal com alface, tomate, queijo prato e molho especial da casa",
                "price": 16.90,
                "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd",
                "category": "Hambúrgueres",
                "is_available": True
            }
            
            response = self.session.post(f"{BACKEND_URL}/products", json=new_product, timeout=10)
            if response.status_code == 200:
                created_product = response.json()
                if (created_product.get("name") == new_product["name"] and 
                    created_product.get("id") and 
                    created_product.get("restaurant_id") == new_product["restaurant_id"]):
                    self.log_test("Create Product", True, "Product created successfully",
                                {"id": created_product["id"], "name": created_product["name"]})
                    return True
                else:
                    self.log_test("Create Product", False, f"Invalid response: {created_product}")
                    return False
            else:
                self.log_test("Create Product", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Create Product", False, f"Error: {str(e)}")
            return False
            
    def test_create_user(self):
        """Test creating a new user"""
        try:
            new_user = {
                "name": "Maria Silva Santos",
                "email": "maria.santos@email.com",
                "phone": "(11) 99876-5432",
                "address": "Rua das Flores, 123 - Jardim Primavera, São Paulo - SP"
            }
            
            response = self.session.post(f"{BACKEND_URL}/users", json=new_user, timeout=10)
            if response.status_code == 200:
                created_user = response.json()
                if (created_user.get("name") == new_user["name"] and 
                    created_user.get("email") == new_user["email"] and 
                    created_user.get("id")):
                    self.created_user_id = created_user["id"]
                    self.log_test("Create User", True, "User created successfully",
                                {"id": created_user["id"], "name": created_user["name"]})
                    return True
                else:
                    self.log_test("Create User", False, f"Invalid response: {created_user}")
                    return False
            else:
                self.log_test("Create User", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Create User", False, f"Error: {str(e)}")
            return False
            
    def test_create_order(self):
        """Test creating a new order"""
        try:
            if not self.created_user_id:
                self.log_test("Create Order", False, "No user ID available for order creation")
                return False
                
            new_order = {
                "user_id": self.created_user_id,
                "restaurant_id": "rest1",
                "restaurant_name": "Burger Palace",
                "items": [
                    {
                        "product_id": "prod1",
                        "product_name": "X-Bacon",
                        "price": 18.90,
                        "quantity": 2
                    },
                    {
                        "product_id": "prod2", 
                        "product_name": "X-Tudo",
                        "price": 22.90,
                        "quantity": 1
                    }
                ],
                "total_amount": 60.70,
                "delivery_address": "Rua das Flores, 123 - Jardim Primavera, São Paulo - SP",
                "phone": "(11) 99876-5432"
            }
            
            response = self.session.post(f"{BACKEND_URL}/orders", json=new_order, timeout=10)
            if response.status_code == 200:
                created_order = response.json()
                if (created_order.get("user_id") == new_order["user_id"] and 
                    created_order.get("id") and 
                    created_order.get("status") == "pending"):
                    self.created_order_id = created_order["id"]
                    self.log_test("Create Order", True, "Order created successfully",
                                {"id": created_order["id"], "status": created_order["status"], 
                                 "total": created_order["total_amount"]})
                    return True
                else:
                    self.log_test("Create Order", False, f"Invalid response: {created_order}")
                    return False
            else:
                self.log_test("Create Order", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Create Order", False, f"Error: {str(e)}")
            return False
            
    def test_get_order(self):
        """Test getting a specific order"""
        try:
            if not self.created_order_id:
                self.log_test("Get Order", False, "No order ID available for testing")
                return False
                
            response = self.session.get(f"{BACKEND_URL}/orders/{self.created_order_id}", timeout=10)
            if response.status_code == 200:
                order = response.json()
                if (order.get("id") == self.created_order_id and 
                    order.get("user_id") == self.created_user_id):
                    self.log_test("Get Order", True, "Order retrieved successfully",
                                {"id": order["id"], "status": order["status"]})
                    return True
                else:
                    self.log_test("Get Order", False, f"Invalid response: {order}")
                    return False
            else:
                self.log_test("Get Order", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get Order", False, f"Error: {str(e)}")
            return False
            
    def test_get_user_orders(self):
        """Test getting all orders for a user"""
        try:
            if not self.created_user_id:
                self.log_test("Get User Orders", False, "No user ID available for testing")
                return False
                
            response = self.session.get(f"{BACKEND_URL}/users/{self.created_user_id}/orders", timeout=10)
            if response.status_code == 200:
                orders = response.json()
                if isinstance(orders, list) and len(orders) > 0:
                    # Check if our created order is in the list
                    order_ids = [order.get("id") for order in orders]
                    if self.created_order_id in order_ids:
                        self.log_test("Get User Orders", True, f"Retrieved {len(orders)} orders for user",
                                    {"count": len(orders), "order_ids": order_ids})
                        return True
                    else:
                        self.log_test("Get User Orders", False, "Created order not found in user orders")
                        return False
                else:
                    self.log_test("Get User Orders", False, "No orders found or invalid response format")
                    return False
            else:
                self.log_test("Get User Orders", False, f"HTTP {response.status_code}: {response.text}")
                return False
        except Exception as e:
            self.log_test("Get User Orders", False, f"Error: {str(e)}")
            return False
            
    def test_update_order_status(self):
        """Test updating order status through different stages"""
        try:
            if not self.created_order_id:
                self.log_test("Update Order Status", False, "No order ID available for testing")
                return False
                
            # Test different status transitions
            statuses_to_test = ["confirmed", "preparing", "ready", "out_for_delivery", "delivered"]
            success_count = 0
            
            for status in statuses_to_test:
                # Update status
                response = self.session.put(f"{BACKEND_URL}/orders/{self.created_order_id}/status?status={status}",
                                          timeout=10)
                
                if response.status_code == 200:
                    result = response.json()
                    if "sucesso" in result.get("message", "").lower():
                        # Verify the status was actually updated
                        verify_response = self.session.get(f"{BACKEND_URL}/orders/{self.created_order_id}", timeout=10)
                        if verify_response.status_code == 200:
                            order = verify_response.json()
                            if order.get("status") == status:
                                success_count += 1
                                self.log_test(f"Update Status to {status}", True, 
                                            f"Status updated successfully to {status}")
                            else:
                                self.log_test(f"Update Status to {status}", False, 
                                            f"Status not updated correctly. Expected: {status}, Got: {order.get('status')}")
                        else:
                            self.log_test(f"Update Status to {status}", False, 
                                        "Could not verify status update")
                    else:
                        self.log_test(f"Update Status to {status}", False, f"Unexpected response: {result}")
                else:
                    self.log_test(f"Update Status to {status}", False, 
                                f"HTTP {response.status_code}: {response.text}")
                
                # Small delay between status updates
                time.sleep(0.5)
                
            return success_count == len(statuses_to_test)
        except Exception as e:
            self.log_test("Update Order Status", False, f"Error: {str(e)}")
            return False
            
    def run_all_tests(self):
        """Run all backend tests in sequence"""
        print("🚀 Starting Backend API Tests for Delivery App")
        print("=" * 60)
        
        # Test sequence following the user's requirements
        tests = [
            ("Health Check", self.test_health_check),
            ("Seed Data", self.test_seed_data),
            ("Get Restaurants", self.test_get_restaurants),
            ("Create Restaurant", self.test_create_restaurant),
            ("Get Restaurant Products", self.test_get_restaurant_products),
            ("Create Product", self.test_create_product),
            ("Create User", self.test_create_user),
            ("Create Order", self.test_create_order),
            ("Get Order", self.test_get_order),
            ("Get User Orders", self.test_get_user_orders),
            ("Update Order Status", self.test_update_order_status)
        ]
        
        passed = 0
        failed = 0
        
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if test_func():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"❌ FAIL {test_name}: Unexpected error - {str(e)}")
                failed += 1
                
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {(passed/(passed+failed)*100):.1f}%")
        
        if failed == 0:
            print("\n🎉 All tests passed! Backend is working correctly.")
        else:
            print(f"\n⚠️  {failed} test(s) failed. Check the details above.")
            
        return passed, failed

if __name__ == "__main__":
    tester = DeliveryAppTester()
    tester.run_all_tests()