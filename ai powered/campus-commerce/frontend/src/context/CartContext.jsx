import { createContext, useContext, useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

const CartContext = createContext(null);

export function CartProvider({ children }) {
  const { student } = useAuth();
  const storageKey = student?.student_id ? `campus_cart_${student.student_id}` : "campus_cart_guest";
  const [items, setItems] = useState([]);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      setItems(saved ? JSON.parse(saved) : []);
    } catch {
      setItems([]);
    }
  }, [storageKey]);

  function persist(nextItems) {
    setItems(nextItems);
    try {
      localStorage.setItem(storageKey, JSON.stringify(nextItems));
    } catch {}
  }

  function addToCart(product) {
    if (!product?.product_id) return false;
    if (items.some((i) => i.product_id === product.product_id)) {
      return false;
    }
    const next = [
      ...items,
      {
        product_id: product.product_id,
        product_name: product.product_name,
        category: product.category,
        condition: product.condition,
        listing_type: product.listing_type || "Sell",
        expected_price: Number(product.expected_price || 0),
        original_price: Number(product.original_price || product.expected_price || 0),
        ai_predicted_price: Number(product.ai_predicted_price || 0),
        product_image: product.product_image,
        seller_student_id: product.seller_student_id,
        seller_name: product.seller_name,
        availability_status: product.availability_status,
      },
    ];
    persist(next);
    return true;
  }

  function removeFromCart(productId) {
    persist(items.filter((i) => i.product_id !== productId));
  }

  function clearCart() {
    persist([]);
  }

  function isInCart(productId) {
    return items.some((i) => i.product_id === productId);
  }

  const totalAmount = items.reduce((sum, i) => sum + Number(i.expected_price || 0), 0);
  const totalOriginal = items.reduce((sum, i) => sum + Number(i.original_price || i.expected_price || 0), 0);

  return (
    <CartContext.Provider
      value={{
        items,
        count: items.length,
        totalAmount,
        totalOriginal,
        addToCart,
        removeFromCart,
        clearCart,
        isInCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  return useContext(CartContext);
}
