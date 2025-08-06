import React, { useState, useEffect } from 'react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || import.meta.env.REACT_APP_BACKEND_URL;

function App() {
  const [currentPage, setCurrentPage] = useState('restaurants');
  const [restaurants, setRestaurants] = useState([]);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState([]);
  const [orders, setOrders] = useState([]);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [user, setUser] = useState({ id: 'user1', name: 'Cliente Teste' });
  const [notifications, setNotifications] = useState([]);
  const [websocket, setWebsocket] = useState(null);

  // Initialize polling for real-time updates (alternative to WebSocket)
  useEffect(() => {
    if (user.id && orders.length > 0) {
      const pollInterval = setInterval(() => {
        fetchUserOrders();
      }, 3000); // Poll every 3 seconds for active orders

      return () => clearInterval(pollInterval);
    }
  }, [user.id, orders.length]);

  // Initialize WebSocket connection (fallback for development)
  useEffect(() => {
    if (user.id) {
      const wsUrl = BACKEND_URL.replace('http', 'ws') + `/ws/${user.id}`;
      
      try {
        const ws = new WebSocket(wsUrl);
        
        ws.onopen = () => {
          console.log('WebSocket conectado');
          setWebsocket(ws);
        };

        ws.onmessage = (event) => {
          const notification = JSON.parse(event.data);
          setNotifications(prev => [notification, ...prev]);
          
          // Update order status if it's a status update
          if (notification.type === 'status_update') {
            fetchUserOrders();
          }
        };

        ws.onclose = () => {
          console.log('WebSocket desconectado - usando polling para atualizações');
        };

        ws.onerror = (error) => {
          console.log('WebSocket não disponível - usando polling para atualizações');
        };

        return () => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.close();
          }
        };
      } catch (error) {
        console.log('WebSocket não disponível - usando polling para atualizações');
      }
    }
  }, [user.id]);

  // Fetch restaurants
  const fetchRestaurants = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/restaurants`);
      const data = await response.json();
      setRestaurants(data);
    } catch (error) {
      console.error('Erro ao buscar restaurantes:', error);
    }
  };

  // Fetch products for a restaurant
  const fetchProducts = async (restaurantId) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/restaurants/${restaurantId}/products`);
      const data = await response.json();
      setProducts(data);
    } catch (error) {
      console.error('Erro ao buscar produtos:', error);
    }
  };

  // Fetch user orders
  const fetchUserOrders = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/users/${user.id}/orders`);
      const data = await response.json();
      setOrders(data);
    } catch (error) {
      console.error('Erro ao buscar pedidos:', error);
    }
  };

  // Add item to cart
  const addToCart = (product) => {
    setCart(prev => {
      const existingItem = prev.find(item => item.product_id === product.id);
      if (existingItem) {
        return prev.map(item => 
          item.product_id === product.id 
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }
      return [...prev, {
        product_id: product.id,
        product_name: product.name,
        price: product.price,
        quantity: 1
      }];
    });
  };

  // Place order
  const placeOrder = async () => {
    if (cart.length === 0) return;

    const totalAmount = cart.reduce((total, item) => total + (item.price * item.quantity), 0);
    
    const orderData = {
      user_id: user.id,
      restaurant_id: selectedRestaurant.id,
      restaurant_name: selectedRestaurant.name,
      items: cart,
      total_amount: totalAmount,
      delivery_address: "Rua Exemplo, 123 - São Paulo, SP",
      phone: "(11) 99999-9999"
    };

    try {
      const response = await fetch(`${BACKEND_URL}/api/orders`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(orderData),
      });

      if (response.ok) {
        const order = await response.json();
        setCart([]);
        setCurrentPage('orders');
        fetchUserOrders();
        alert('Pedido realizado com sucesso!');
      }
    } catch (error) {
      console.error('Erro ao fazer pedido:', error);
      alert('Erro ao fazer pedido');
    }
  };

  // Load initial data
  useEffect(() => {
    fetchRestaurants();
    fetchUserOrders();
    
    // Seed initial data
    fetch(`${BACKEND_URL}/api/seed-data`, { method: 'POST' })
      .then(() => fetchRestaurants())
      .catch(console.error);
  }, []);

  const getStatusColor = (status) => {
    const colors = {
      pending: 'bg-yellow-100 text-yellow-800',
      confirmed: 'bg-blue-100 text-blue-800',
      preparing: 'bg-orange-100 text-orange-800',
      ready: 'bg-purple-100 text-purple-800',
      out_for_delivery: 'bg-indigo-100 text-indigo-800',
      delivered: 'bg-green-100 text-green-800',
      cancelled: 'bg-red-100 text-red-800'
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const getStatusText = (status) => {
    const texts = {
      pending: 'Aguardando',
      confirmed: 'Confirmado',
      preparing: 'Preparando',
      ready: 'Pronto',
      out_for_delivery: 'Saiu para entrega',
      delivered: 'Entregue',
      cancelled: 'Cancelado'
    };
    return texts[status] || status;
  };

  const simulateStatusUpdate = async (orderId) => {
    const statuses = ['confirmed', 'preparing', 'ready', 'out_for_delivery', 'delivered'];
    
    for (const status of statuses) {
      await new Promise(resolve => setTimeout(resolve, 3000)); // Wait 3 seconds
      
      try {
        await fetch(`${BACKEND_URL}/api/orders/${orderId}/status`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(status),
        });
      } catch (error) {
        console.error('Erro ao simular atualização:', error);
        break;
      }
    }
  };

  const renderRestaurants = () => (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">DeliveryApp</h1>
              <p className="text-gray-600">Encontre os melhores restaurantes</p>
            </div>
            <div className="flex space-x-4">
              <button
                onClick={() => setCurrentPage('orders')}
                className="relative bg-orange-600 text-white px-4 py-2 rounded-lg hover:bg-orange-700"
              >
                Meus Pedidos
                {orders.length > 0 && (
                  <span className="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center">
                    {orders.length}
                  </span>
                )}
              </button>
              {notifications.length > 0 && (
                <div className="relative">
                  <button className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">
                    Notificações ({notifications.length})
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Hero Section */}
      <div className="relative bg-gradient-to-r from-orange-500 to-red-600 text-white">
        <div className="absolute inset-0 bg-black opacity-40"></div>
        <div className="relative max-w-7xl mx-auto px-4 py-20">
          <div className="text-center">
            <h2 className="text-4xl font-bold mb-4">Comida deliciosa, entregue rapidamente</h2>
            <p className="text-xl opacity-90">Descubra os melhores restaurantes da sua região</p>
          </div>
        </div>
        <div className="absolute inset-0 bg-cover bg-center opacity-20" 
             style={{backgroundImage: 'url(https://images.unsplash.com/photo-1617347454431-f49d7ff5c3b1?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NjZ8MHwxfHNlYXJjaHwxfHxmb29kJTIwZGVsaXZlcnl8ZW58MHx8fHwxNzU0NDc4NDAzfDA&ixlib=rb-4.1.0&q=85)'}}></div>
      </div>

      {/* Restaurants List */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        <h3 className="text-2xl font-bold mb-6">Restaurantes Disponíveis</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {restaurants.map((restaurant) => (
            <div key={restaurant.id} className="bg-white rounded-lg shadow-md overflow-hidden hover:shadow-lg transition-shadow">
              <img 
                src={restaurant.image_url} 
                alt={restaurant.name}
                className="w-full h-48 object-cover"
              />
              <div className="p-6">
                <div className="flex justify-between items-start mb-2">
                  <h4 className="text-xl font-semibold">{restaurant.name}</h4>
                  <div className="flex items-center">
                    <span className="text-yellow-500">★</span>
                    <span className="ml-1 text-gray-600">{restaurant.rating}</span>
                  </div>
                </div>
                <p className="text-gray-600 mb-3">{restaurant.description}</p>
                <div className="flex justify-between items-center text-sm text-gray-500 mb-4">
                  <span>{restaurant.delivery_time}</span>
                  <span>Taxa: R$ {restaurant.delivery_fee.toFixed(2)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-500">Mín: R$ {restaurant.min_order.toFixed(2)}</span>
                  <button
                    onClick={() => {
                      setSelectedRestaurant(restaurant);
                      fetchProducts(restaurant.id);
                      setCurrentPage('menu');
                    }}
                    className="bg-orange-600 text-white px-6 py-2 rounded-lg hover:bg-orange-700 transition-colors"
                  >
                    Ver Cardápio
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );

  const renderMenu = () => (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setCurrentPage('restaurants')}
                className="text-gray-600 hover:text-gray-900"
              >
                ← Voltar
              </button>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">{selectedRestaurant?.name}</h1>
                <p className="text-gray-600">{selectedRestaurant?.cuisine_type}</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              {cart.length > 0 && (
                <div className="bg-orange-600 text-white px-4 py-2 rounded-lg">
                  Carrinho: {cart.reduce((total, item) => total + item.quantity, 0)} itens
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Products */}
          <div className="lg:col-span-2">
            <h3 className="text-2xl font-bold mb-6">Cardápio</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {products.map((product) => (
                <div key={product.id} className="bg-white rounded-lg shadow-md overflow-hidden">
                  <img 
                    src={product.image_url} 
                    alt={product.name}
                    className="w-full h-32 object-cover"
                  />
                  <div className="p-4">
                    <h4 className="text-lg font-semibold mb-2">{product.name}</h4>
                    <p className="text-gray-600 text-sm mb-3">{product.description}</p>
                    <div className="flex justify-between items-center">
                      <span className="text-xl font-bold text-orange-600">
                        R$ {product.price.toFixed(2)}
                      </span>
                      <button
                        onClick={() => addToCart(product)}
                        className="bg-orange-600 text-white px-4 py-2 rounded-lg hover:bg-orange-700 transition-colors"
                      >
                        Adicionar
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Cart */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg shadow-md p-6 sticky top-4">
              <h4 className="text-xl font-semibold mb-4">Seu Pedido</h4>
              {cart.length === 0 ? (
                <p className="text-gray-500">Carrinho vazio</p>
              ) : (
                <>
                  <div className="space-y-3 mb-4">
                    {cart.map((item) => (
                      <div key={item.product_id} className="flex justify-between items-center">
                        <div className="flex-1">
                          <p className="font-medium">{item.product_name}</p>
                          <p className="text-sm text-gray-500">
                            {item.quantity}x R$ {item.price.toFixed(2)}
                          </p>
                        </div>
                        <span className="font-semibold">
                          R$ {(item.price * item.quantity).toFixed(2)}
                        </span>
                      </div>
                    ))}
                  </div>
                  <div className="border-t pt-4">
                    <div className="flex justify-between items-center text-lg font-bold">
                      <span>Total:</span>
                      <span className="text-orange-600">
                        R$ {cart.reduce((total, item) => total + (item.price * item.quantity), 0).toFixed(2)}
                      </span>
                    </div>
                    <button
                      onClick={placeOrder}
                      className="w-full bg-green-600 text-white py-3 rounded-lg hover:bg-green-700 transition-colors mt-4"
                    >
                      Finalizar Pedido
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderOrders = () => (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setCurrentPage('restaurants')}
                className="text-gray-600 hover:text-gray-900"
              >
                ← Voltar
              </button>
              <h1 className="text-2xl font-bold text-gray-900">Meus Pedidos</h1>
            </div>
          </div>
        </div>
      </div>

      {/* Notifications */}
      {notifications.length > 0 && (
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h4 className="font-semibold mb-2">Notificações Recentes:</h4>
            {notifications.slice(0, 3).map((notification, index) => (
              <div key={index} className="text-sm text-blue-800 mb-1">
                {notification.message}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Orders List */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        {orders.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-500 text-lg">Você ainda não fez nenhum pedido</p>
            <button
              onClick={() => setCurrentPage('restaurants')}
              className="mt-4 bg-orange-600 text-white px-6 py-3 rounded-lg hover:bg-orange-700"
            >
              Fazer Primeiro Pedido
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            {orders.map((order) => (
              <div key={order.id} className="bg-white rounded-lg shadow-md p-6">
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h4 className="text-lg font-semibold">{order.restaurant_name}</h4>
                    <p className="text-gray-600">Pedido #{order.id.slice(0, 8)}</p>
                    <p className="text-sm text-gray-500">
                      {new Date(order.created_at).toLocaleString('pt-BR')}
                    </p>
                  </div>
                  <div className="text-right">
                    <div className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(order.status)}`}>
                      {getStatusText(order.status)}
                    </div>
                    <p className="text-lg font-bold text-gray-900 mt-2">
                      R$ {order.total_amount.toFixed(2)}
                    </p>
                  </div>
                </div>

                {/* Order Items */}
                <div className="mb-4">
                  <h5 className="font-medium mb-2">Itens:</h5>
                  <div className="space-y-1">
                    {order.items.map((item, index) => (
                      <div key={index} className="flex justify-between text-sm">
                        <span>{item.quantity}x {item.product_name}</span>
                        <span>R$ {(item.price * item.quantity).toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex space-x-3">
                  <button
                    onClick={() => setSelectedOrder(order)}
                    className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
                  >
                    Rastrear Pedido
                  </button>
                  {order.status === 'pending' && (
                    <button
                      onClick={() => simulateStatusUpdate(order.id)}
                      className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700"
                    >
                      Simular Progresso
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="App">
      {currentPage === 'restaurants' && renderRestaurants()}
      {currentPage === 'menu' && renderMenu()}
      {currentPage === 'orders' && renderOrders()}
    </div>
  );
}

export default App;