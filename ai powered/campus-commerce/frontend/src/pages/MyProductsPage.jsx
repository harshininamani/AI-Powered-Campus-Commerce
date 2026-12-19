import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../services/api";

const CONDITIONS = ["Like New", "Very Good", "Good", "Used"];

export default function MyProductsPage() {
  const [products, setProducts] = useState([]);
  const [salesOrders, setSalesOrders] = useState([]);
  const [incomingExchanges, setIncomingExchanges] = useState([]);
  const [editingId, setEditingId] = useState("");
  const [editForm, setEditForm] = useState({ expected_price: "", condition: "Good", availability_status: "AVAILABLE" });
  const [processingId, setProcessingId] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function loadAll() {
    try {
      const [pRes, oRes, exRes] = await Promise.all([
        apiRequest("/api/products/my"),
        apiRequest("/api/orders/my-sales"),
        apiRequest("/api/exchanges/my").catch(() => ({ incoming: [] })),
      ]);
      setProducts(pRes.products || []);
      setSalesOrders(oRes.orders || []);
      setIncomingExchanges(exRes.incoming || []);
    } catch {}
  }

  useEffect(() => {
    loadAll();
    const timer = setInterval(loadAll, 5000);
    window.addEventListener("focus", loadAll);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", loadAll);
    };
  }, []);

  function startEdit(p) {
    setEditingId(p.product_id);
    setEditForm({
      expected_price: Math.round(p.expected_price || 0),
      condition: CONDITIONS.includes(p.condition) ? p.condition : "Good",
      availability_status: p.availability_status || "AVAILABLE",
    });
  }

  async function saveEdit(e, productId) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/products/${productId}`, {
        method: "PUT",
        body: JSON.stringify({
          expected_price: Number(editForm.expected_price),
          condition: editForm.condition,
          availability_status: editForm.availability_status,
        }),
      });
      setNotice(res.message);
      setEditingId("");
      loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function removeListing(productId) {
    setError("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/products/${productId}`, { method: "DELETE" });
      setNotice(res.message);
      loadAll();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleOrderDecision(orderId, decision, buyerName, productName) {
    setError("");
    setNotice("");
    setProcessingId(orderId);
    try {
      await apiRequest(`/api/orders/${orderId}/respond`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setNotice(
        decision === "APPROVE"
          ? `✓ Approved! '${productName}' marked Ready to Sell for ${buyerName}. Email sent & buyer's dashboard updated automatically.`
          : `Request ${orderId} rejected and listing restored to AVAILABLE.`
      );
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setProcessingId("");
    }
  }

  async function handleExchangeDecision(exchangeId, decision) {
    setError("");
    setNotice("");
    setProcessingId(exchangeId);
    try {
      const res = await apiRequest(`/api/exchanges/${exchangeId}/respond`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setNotice(res.message);
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setProcessingId("");
    }
  }

  const availableCount = products.filter((p) => p.availability_status === "AVAILABLE").length;
  const pendingCount =
    salesOrders.filter((o) => o.order_status === "PENDING").length +
    incomingExchanges.filter((ex) => ex.exchange_status === "PENDING").length;
  const soldCount = products.filter((p) => ["SOLD", "RENTED", "EXCHANGED"].includes(p.availability_status)).length;

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "16px" }}>
        <div>
          <h1 style={{ color: "var(--navy)" }}>My Uploaded Products & Live Status</h1>
          <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
            Track every item you uploaded, edit prices, and approve buyer requests directly here.
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-outline" onClick={loadAll}>↻ Refresh Status</button>
          <Link to="/trade?tab=sell" className="btn btn-yellow">+ Upload Product</Link>
        </div>
      </div>

      {/* Live Status KPI Bar */}
      <div className="grid-4" style={{ marginBottom: "20px" }}>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Uploaded by Me</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--navy)" }}>{products.length}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Currently Available</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#15803d" }}>{availableCount}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Someone Wants My Item</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "#b45309" }}>{pendingCount}</div>
        </div>
        <div className="card" style={{ padding: "14px 18px" }}>
          <div style={{ color: "var(--muted)", fontSize: "0.8rem", fontWeight: 700 }}>Sold / Approved</div>
          <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--blue)" }}>{soldCount}</div>
        </div>
      </div>

      {notice && <div className="alert alert-success">{notice}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {products.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: "36px" }}>
          <h2 style={{ color: "var(--navy)", marginBottom: "8px" }}>No Uploaded Products Yet</h2>
          <p style={{ color: "var(--muted)", marginBottom: "16px" }}>
            Upload your second-hand campus items and track buyer interest right here.
          </p>
          <Link to="/trade?tab=sell" className="btn btn-yellow">+ Upload Your First Product</Link>
        </div>
      ) : (
        <div className="grid-3">
          {products.map((p) => {
            const orig = Math.round(p.original_price || 0);
            const sell = Math.round(p.expected_price || 0);
            const pct = orig > sell ? Math.round(((orig - sell) / orig) * 100) : 0;

            const itemOrders = salesOrders.filter((o) => o.product_id === p.product_id);
            const pendingOrder = itemOrders.find((o) => o.order_status === "PENDING");
            const approvedOrder = itemOrders.find((o) => o.order_status === "APPROVED");

            const itemExchanges = incomingExchanges.filter((ex) => ex.requested_product_id === p.product_id);
            const pendingEx = itemExchanges.find((ex) => ex.exchange_status === "PENDING");
            const approvedEx = itemExchanges.find((ex) => ex.exchange_status === "APPROVED");

            return (
              <div key={p.product_id} className="product-card">
                <div className="product-img-box">
                  <span className="badge badge-navy" style={{ position: "absolute", top: 10, left: 10 }}>{p.listing_type}</span>
                  <span
                    className={`badge ${p.availability_status === "AVAILABLE" ? "badge-ok" : p.availability_status === "PENDING_APPROVAL" ? "badge-warn" : "badge-navy"}`}
                    style={{ position: "absolute", top: 10, right: 10 }}
                  >
                    {p.availability_status}
                  </span>
                  {pct > 0 && (
                    <span className="badge" style={{ position: "absolute", bottom: 10, left: 10, background: "#16a34a", color: "#fff" }}>
                      {pct}% OFF
                    </span>
                  )}
                  <img src={p.product_image} alt={p.product_name} />
                </div>

                <div style={{ padding: "14px", display: "flex", flexDirection: "column", flex: 1, gap: "8px" }}>
                  <div>
                    <div style={{ fontSize: "0.74rem", color: "var(--blue)", fontWeight: 700 }}>{p.category}</div>
                    <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "1.02rem" }}>{p.product_name}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>Condition: {p.condition}</div>
                  </div>

                  <div>
                    <span style={{ fontWeight: 800, color: "#0f3566", fontSize: "1.14rem" }}>₹{sell}</span>{" "}
                    {orig > sell && (
                      <small style={{ textDecoration: "line-through", color: "var(--muted)" }}>₹{orig}</small>
                    )}{" "}
                    {orig > sell && (
                      <small style={{ color: "#15803d", fontWeight: 700 }}>(Save ₹{orig - sell})</small>
                    )}
                  </div>

                  {/* Live Buyer Request / Status Box */}
                  {pendingOrder && (
                    <div style={{ padding: "10px", background: "#fefce8", border: "1px solid #fde047", borderRadius: "10px", fontSize: "0.82rem" }}>
                      <div style={{ fontWeight: 800, color: "#854d0e", marginBottom: "4px" }}>
                        🔔 Someone wants your product!
                      </div>
                      <div style={{ marginBottom: "8px", color: "#1e293b" }}>
                        <strong>{pendingOrder.buyer_name}</strong> ({pendingOrder.buyer_student_id}) requested to{" "}
                        {pendingOrder.transaction_type === "Rent" ? `rent (${pendingOrder.rental_period || "1 Week"})` : "buy"} ({pendingOrder.order_id}).
                      </div>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn btn-green"
                          style={{ flex: 1, padding: "6px 8px", fontSize: "0.78rem" }}
                          disabled={processingId === pendingOrder.order_id}
                          onClick={() => handleOrderDecision(pendingOrder.order_id, "APPROVE", pendingOrder.buyer_name, p.product_name)}
                        >
                          {processingId === pendingOrder.order_id ? "..." : "✅ Approve & Ready"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-red"
                          style={{ padding: "6px 10px", fontSize: "0.78rem" }}
                          disabled={processingId === pendingOrder.order_id}
                          onClick={() => handleOrderDecision(pendingOrder.order_id, "REJECT", pendingOrder.buyer_name, p.product_name)}
                        >
                          ✕ Reject
                        </button>
                      </div>
                    </div>
                  )}

                  {approvedOrder && (
                    <div style={{ padding: "10px", background: "#f0fdf4", border: "1px solid #86efac", borderRadius: "10px", fontSize: "0.82rem", color: "#166534" }}>
                      <strong>✓ Approved & Ready to Sell ({approvedOrder.order_id})</strong><br />
                      Buyer: <strong>{approvedOrder.buyer_name}</strong> ({approvedOrder.buyer_student_id})
                      {approvedOrder.buyer_contact?.email ? ` • ${approvedOrder.buyer_contact.email}` : ""}
                    </div>
                  )}

                  {pendingEx && (
                    <div style={{ padding: "10px", background: "#eff6ff", border: "1px solid #93c5fd", borderRadius: "10px", fontSize: "0.82rem" }}>
                      <div style={{ fontWeight: 700, color: "var(--navy)", marginBottom: "4px" }}>
                        🔄 Exchange Offer ({pendingEx.exchange_id})
                      </div>
                      <div style={{ marginBottom: "8px" }}>
                        <strong>{pendingEx.requester_name}</strong> offered <strong>{pendingEx.offered_product?.product_name}</strong>
                      </div>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn btn-green"
                          style={{ flex: 1, padding: "6px 8px", fontSize: "0.78rem" }}
                          disabled={processingId === pendingEx.exchange_id}
                          onClick={() => handleExchangeDecision(pendingEx.exchange_id, "APPROVE")}
                        >
                          ✓ Approve Exchange
                        </button>
                        <button
                          type="button"
                          className="btn btn-red"
                          style={{ padding: "6px 10px", fontSize: "0.78rem" }}
                          disabled={processingId === pendingEx.exchange_id}
                          onClick={() => handleExchangeDecision(pendingEx.exchange_id, "REJECT")}
                        >
                          ✕ Reject
                        </button>
                      </div>
                    </div>
                  )}

                  {approvedEx && (
                    <div style={{ padding: "10px", background: "#f0fdf4", border: "1px solid #86efac", borderRadius: "10px", fontSize: "0.82rem", color: "#166534" }}>
                      <strong>✓ Exchanged ({approvedEx.exchange_id})</strong> with {approvedEx.requester_name}
                    </div>
                  )}

                  {editingId === p.product_id ? (
                    <form onSubmit={(e) => saveEdit(e, p.product_id)} style={{ display: "grid", gap: "8px", marginTop: "auto" }}>
                      <input
                        type="number"
                        className="form-control"
                        value={editForm.expected_price}
                        onChange={(e) => setEditForm({ ...editForm, expected_price: e.target.value })}
                        placeholder="Selling Price ₹"
                        required
                      />
                      <select
                        className="form-control"
                        value={editForm.condition}
                        onChange={(e) => setEditForm({ ...editForm, condition: e.target.value })}
                      >
                        {CONDITIONS.map((c) => <option key={c}>{c}</option>)}
                      </select>
                      <select
                        className="form-control"
                        value={editForm.availability_status}
                        onChange={(e) => setEditForm({ ...editForm, availability_status: e.target.value })}
                      >
                        <option value="AVAILABLE">AVAILABLE</option>
                        <option value="SOLD">SOLD</option>
                        <option value="EXCHANGED">EXCHANGED</option>
                        <option value="RENTED">RENTED</option>
                      </select>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button type="submit" className="btn btn-green" style={{ flex: 1, padding: "6px", fontSize: "0.8rem" }}>Save</button>
                        <button type="button" className="btn btn-outline" style={{ padding: "6px", fontSize: "0.8rem" }} onClick={() => setEditingId("")}>Cancel</button>
                      </div>
                    </form>
                  ) : (
                    <div style={{ display: "grid", gap: "6px", marginTop: "auto" }}>
                      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
                        <button type="button" className="btn btn-outline" style={{ padding: "6px", fontSize: "0.78rem" }} onClick={() => startEdit(p)}>
                          ✎ Edit
                        </button>
                        <button type="button" className="btn btn-red" style={{ padding: "6px", fontSize: "0.78rem" }} onClick={() => removeListing(p.product_id)}>
                          🗑 Remove
                        </button>
                      </div>
                      <Link to={`/products/${p.product_id}`} className="btn btn-navy" style={{ width: "100%", padding: "6px", fontSize: "0.8rem" }}>
                        View Listing
                      </Link>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
