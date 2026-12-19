import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { apiRequest } from "../services/api";

export default function CartPage() {
  const { student } = useAuth();
  const { items, count, totalAmount, totalOriginal, removeFromCart, clearCart } = useCart();
  const [placing, setPlacing] = useState(false);
  const [results, setResults] = useState([]);
  const [error, setError] = useState("");

  const totalSavings = Math.max(0, Math.round(totalOriginal - totalAmount));

  async function handleCheckout() {
    if (items.length === 0) return;
    setPlacing(true);
    setError("");
    const placed = [];
    const failed = [];

    for (const item of items) {
      if (item.seller_student_id === student?.student_id) {
        failed.push(`${item.product_name}: You cannot buy your own listing.`);
        continue;
      }
      try {
        const res = await apiRequest("/api/orders", {
          method: "POST",
          body: JSON.stringify({
            product_id: item.product_id,
            ...(item.listing_type === "Rent" ? { rental_period: "1 Week" } : {}),
          }),
        });
        placed.push({
          order_id: res.order.order_id,
          product_name: item.product_name,
          seller_name: item.seller_name,
          email_status: res.email_log?.delivery_status || "LOGGED",
        });
        removeFromCart(item.product_id);
      } catch (e) {
        failed.push(`${item.product_name}: ${e.message}`);
      }
    }

    setResults(placed);
    if (failed.length > 0) {
      setError(failed.join(" | "));
    }
    setPlacing(false);
  }

  return (
    <div className="container" style={{ paddingTop: "10px" }}>
      {results.length > 0 && (
        <div className="alert alert-success" style={{ marginBottom: "18px" }}>
          <div style={{ fontWeight: 700, marginBottom: "6px" }}>
            ✓ Order request(s) placed! Approval emails with [APPROVE ORDER] / [REJECT ORDER] links have been sent to each owner:
          </div>
          <ul style={{ margin: "0 0 8px 18px" }}>
            {results.map((r) => (
              <li key={r.order_id}>
                <strong>{r.product_name}</strong> ({r.order_id}) — Seller: {r.seller_name} ({r.email_status})
              </li>
            ))}
          </ul>
          <Link to="/trade?tab=orders" className="btn btn-navy" style={{ padding: "6px 14px", fontSize: "0.84rem" }}>
            Track Orders & Owner Approval →
          </Link>
        </div>
      )}

      {error && <div className="alert alert-error">{error}</div>}

      {count === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "42px 24px" }}>
          <div style={{ fontSize: "3rem", marginBottom: "10px" }}>🛒</div>
          <h2 style={{ color: "var(--navy)", marginBottom: "8px" }}>Your Cart is empty!</h2>
          <p style={{ color: "var(--muted)", marginBottom: "18px" }}>
            Browse campus items and click <strong>Add to Cart</strong> or <strong>Buy Now</strong> to send an approval request email to the seller.
          </p>
          <div style={{ display: "flex", gap: "10px", justifyContent: "center", flexWrap: "wrap" }}>
            <Link to="/marketplace" className="btn btn-yellow">Browse Campus Products →</Link>
            <Link to="/trade?tab=sell" className="btn btn-navy">📦 Seller Upload</Link>
          </div>
        </div>
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.8fr) minmax(280px, 1fr)", gap: "20px", alignItems: "start" }}>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px", borderBottom: "1px solid var(--border)", paddingBottom: "10px" }}>
              <h2 style={{ color: "var(--navy)", fontSize: "1.18rem" }}>My Cart ({count} {count === 1 ? "item" : "items"})</h2>
              <button type="button" className="btn btn-outline" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={clearCart}>
                Clear Cart
              </button>
            </div>

            <div style={{ display: "grid", gap: "14px" }}>
              {items.map((item) => (
                <div
                  key={item.product_id}
                  style={{
                    display: "flex",
                    gap: "16px",
                    paddingBottom: "14px",
                    borderBottom: "1px solid var(--border)",
                    alignItems: "center",
                    flexWrap: "wrap",
                  }}
                >
                  <img
                    src={item.product_image}
                    alt={item.product_name}
                    style={{ width: "86px", height: "86px", objectFit: "contain", background: "#f8fafc", borderRadius: "10px", padding: "6px" }}
                  />
                  <div style={{ flex: 1, minWidth: "200px" }}>
                    <Link to={`/products/${item.product_id}`} style={{ fontWeight: 700, color: "var(--navy)", fontSize: "1.02rem" }}>
                      {item.product_name}
                    </Link>
                    <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginTop: "3px" }}>
                      {item.category} • Condition: {item.condition} • Seller: {item.seller_name}
                    </div>
                    <div style={{ marginTop: "6px", display: "flex", alignItems: "baseline", gap: "10px" }}>
                      <span style={{ fontWeight: 800, fontSize: "1.15rem", color: "#c2410c" }}>
                        ₹{Math.round(item.expected_price)}
                      </span>
                      {item.original_price > item.expected_price && (
                        <span style={{ textDecoration: "line-through", color: "var(--muted)", fontSize: "0.85rem" }}>
                          ₹{Math.round(item.original_price)}
                        </span>
                      )}
                      {item.ai_predicted_price > 0 && (
                        <span className="badge badge-navy" style={{ fontSize: "0.74rem" }}>
                          AI Fair Price: ₹{Math.round(item.ai_predicted_price)}
                        </span>
                      )}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                    <Link to={`/products/${item.product_id}`} className="btn btn-outline" style={{ padding: "6px 12px", fontSize: "0.82rem" }}>
                      Details
                    </Link>
                    <button
                      type="button"
                      className="btn btn-red"
                      style={{ padding: "6px 12px", fontSize: "0.82rem" }}
                      onClick={() => removeFromCart(item.product_id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card" style={{ position: "sticky", top: "20px" }}>
            <h3 style={{ color: "var(--muted)", fontSize: "0.9rem", textTransform: "uppercase", letterSpacing: "0.6px", borderBottom: "1px solid var(--border)", paddingBottom: "10px", marginBottom: "14px" }}>
              Price Details
            </h3>
            <div style={{ display: "grid", gap: "10px", fontSize: "0.94rem", marginBottom: "16px" }}>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span>Price ({count} {count === 1 ? "item" : "items"})</span>
                <span>₹{Math.round(totalOriginal)}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", color: "#15803d" }}>
                <span>Campus Student Savings</span>
                <span>− ₹{totalSavings}</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span>Campus Pickup / Meetup</span>
                <span style={{ color: "#15803d", fontWeight: 700 }}>FREE</span>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", borderTop: "1px dashed var(--border)", paddingTop: "10px", fontWeight: 800, fontSize: "1.12rem", color: "var(--navy)" }}>
                <span>Total Payable</span>
                <span>₹{Math.round(totalAmount)}</span>
              </div>
            </div>

            <div className="alert alert-info" style={{ fontSize: "0.8rem", marginBottom: "14px" }}>
              Clicking <strong>Place Order</strong> sends an approval email to each product owner. Seller phone & email unlock as soon as they approve!
            </div>

            <button
              type="button"
              className="btn btn-yellow"
              style={{ width: "100%", fontSize: "1rem", padding: "12px" }}
              onClick={handleCheckout}
              disabled={placing}
            >
              {placing ? "Sending Emails to Owners..." : `⚡ Place Order (${count})`}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
