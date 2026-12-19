import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { apiRequest } from "../services/api";

export default function DashboardPage() {
  const { student } = useAuth();
  const { count } = useCart();

  const [summary, setSummary] = useState(null);
  const [approvedOrders, setApprovedOrders] = useState([]);

  useEffect(() => {
    function loadDashboard() {
      apiRequest("/api/dashboard/summary").then(setSummary).catch(() => {});
      apiRequest("/api/orders/my-purchases")
        .then((res) => setApprovedOrders((res.orders || []).filter((o) => o.order_status === "APPROVED")))
        .catch(() => {});
    }
    loadDashboard();
    const timer = setInterval(loadDashboard, 5000);
    window.addEventListener("focus", loadDashboard);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", loadDashboard);
    };
  }, []);

  const m = summary?.metrics || {};

  return (
    <div className="container">
      <div
        className="card"
        style={{
          background: "linear-gradient(120deg, #eff6ff 0%, #dbeafe 55%, #bfdbfe 100%)",
          borderColor: "#93c5fd",
          marginBottom: "22px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "16px",
        }}
      >
        <div style={{ maxWidth: "620px" }}>
          <span className="badge badge-navy" style={{ marginBottom: "8px" }}>
            {student?.student_id} • {student?.department} ({student?.year})
          </span>
          <h1 style={{ fontSize: "2rem", color: "var(--navy)", lineHeight: 1.2 }}>
            Give Your Products a Second Life!
          </h1>
          <p style={{ color: "#1e3a8a", marginTop: "6px", fontSize: "1.02rem" }}>
            Buy, Sell, Exchange and Rent Affordable Products Within Your Campus.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <Link to="/trade?tab=cart" className="btn btn-yellow">
            🛒 Cart ({count})
          </Link>
          <Link to="/trade?tab=sell" className="btn btn-navy">
            📦 Seller Upload
          </Link>
          <Link to="/marketplace" className="btn btn-outline" style={{ background: "#fff" }}>
            Browse All Products →
          </Link>
        </div>
      </div>

      {(m.pending_approvals ?? 0) > 0 && (
        <div
          className="alert alert-info"
          style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "18px", background: "#fef9c3", borderColor: "#fde047", color: "#854d0e" }}
        >
          <span>
            🔔 <strong>{m.pending_approvals}</strong> buyer order request(s) — someone wants your product!
          </span>
          <Link to="/buyer-requests" className="btn btn-navy" style={{ padding: "8px 16px", fontSize: "0.86rem" }}>
            Open Buyer Requests & Approve →
          </Link>
        </div>
      )}

      {/* Quick KPI Strip */}
      <div className="grid-4" style={{ marginBottom: "22px" }}>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>My Uploads</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--navy)" }}>{m.total_uploaded ?? 0}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Purchase Requests</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--navy)" }}>{m.my_purchase_requests ?? 0}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Pending Owner Approvals</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#b45309" }}>{m.pending_approvals ?? 0}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Approved Orders</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#15803d" }}>{m.approved_orders ?? 0}</div>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
          <h2 style={{ color: "var(--navy)", fontSize: "1.15rem" }}>Approved Orders & Seller Contacts</h2>
          <Link to="/trade?tab=orders" style={{ color: "var(--blue)", fontWeight: 700, fontSize: "0.85rem" }}>View All Orders →</Link>
        </div>
        {approvedOrders.length === 0 ? (
          <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
            No approved purchase orders yet. Add any item to <strong>Cart</strong> (and Place Order) or click <strong>Buy Now</strong> to send an approval email to the owner. Once the owner approves in the email, their details and products appear here automatically!
          </p>
        ) : (
          approvedOrders.map((ord) => (
            <div key={ord.order_id} style={{ padding: "16px", borderRadius: "12px", background: "#f0fdf4", border: "1px solid #86efac", marginBottom: "14px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "8px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                  {ord.product?.product_image && (
                    <img
                      src={ord.product.product_image}
                      alt={ord.product.product_name}
                      style={{ width: "52px", height: "52px", objectFit: "contain", borderRadius: "8px", background: "#fff", padding: "4px" }}
                    />
                  )}
                  <div>
                    <div style={{ fontWeight: 800, color: "#166534", fontSize: "1.02rem" }}>
                      {ord.product?.product_name} ({ord.order_id}) — APPROVED
                    </div>
                    <div style={{ fontSize: "0.82rem", color: "#1e293b" }}>
                      Price: <strong>₹{Math.round(ord.product?.expected_price || 0)}</strong>{" "}
                      {ord.product?.original_price > ord.product?.expected_price && (
                        <span style={{ textDecoration: "line-through", color: "var(--muted)" }}>
                          ₹{Math.round(ord.product.original_price)}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <span className="badge badge-ok">APPROVED • READY TO SELL</span>
              </div>

              {ord.seller_contact && (
                <div style={{ marginTop: "8px", padding: "12px", background: "#ffffff", borderRadius: "10px", border: "1px solid #bbf7d0" }}>
                  <div style={{ fontWeight: 700, color: "var(--navy)", marginBottom: "4px", fontSize: "0.9rem" }}>
                    Owner Details:
                  </div>
                  <div style={{ fontSize: "0.88rem", color: "#1e293b", marginBottom: "10px", lineHeight: 1.6 }}>
                    <strong>Name:</strong> {ord.seller_contact.name} ({ord.seller_contact.student_id})<br />
                    <strong>Mobile:</strong> {ord.seller_contact.phone} • <strong>Email:</strong> {ord.seller_contact.email}
                  </div>
                  <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                    <a href={`tel:${ord.seller_contact.phone}`} className="btn btn-green" style={{ padding: "6px 14px", fontSize: "0.82rem" }}>📞 Contact Owner</a>
                    <a href={`mailto:${ord.seller_contact.email}`} className="btn btn-navy" style={{ padding: "6px 14px", fontSize: "0.82rem" }}>✉️ Email Owner</a>
                  </div>
                </div>
              )}

              {Array.isArray(ord.seller_products) && ord.seller_products.length > 0 && (
                <div style={{ marginTop: "12px" }}>
                  <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.86rem", marginBottom: "8px" }}>
                    More Products by {ord.seller_contact?.name}:
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))", gap: "10px" }}>
                    {ord.seller_products.map((sp) => (
                      <Link
                        key={sp.product_id}
                        to={`/products/${sp.product_id}`}
                        style={{ background: "#fff", border: "1px solid #bbf7d0", borderRadius: "10px", padding: "8px", display: "flex", flexDirection: "column", gap: "4px" }}
                      >
                        <img
                          src={sp.product_image}
                          alt={sp.product_name}
                          style={{ width: "100%", height: "84px", objectFit: "contain", background: "#f8fafc", borderRadius: "6px" }}
                        />
                        <div style={{ fontWeight: 700, fontSize: "0.8rem", color: "var(--navy)" }}>{sp.product_name}</div>
                        <div style={{ fontSize: "0.8rem", fontWeight: 800, color: "#0f3566" }}>
                          ₹{Math.round(sp.expected_price)}{" "}
                          <small style={{ textDecoration: "line-through", color: "var(--muted)", fontWeight: 500 }}>
                            ₹{Math.round(sp.original_price)}
                          </small>
                        </div>
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
