import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { apiRequest } from "../services/api";

function OrderTimeline({ status }) {
  // Map order_status (PENDING / APPROVED / REJECTED) onto 4-stage visual progress
  const stages = [
    { label: "Order Placed", done: true },
    { label: "Seller Confirmed", done: status === "APPROVED" },
    { label: "Ready for Pickup", done: status === "APPROVED" },
    { label: "Completed", done: false },
  ];

  return (
    <div>
      <div className="timeline">
        {stages.map((st, idx) => (
          <div key={st.label} className={`timeline-step ${st.done ? "done" : ""}`}>
            <div className="step-circle">{st.done ? "✓" : idx + 1}</div>
            <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.88rem" }}>{st.label}</div>
            <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
              {st.done ? "(Confirmed)" : status === "REJECTED" && idx === 1 ? "(Rejected)" : "(Pending)"}
            </div>
          </div>
        ))}
      </div>
      <div className={`alert ${status === "REJECTED" ? "alert-error" : "alert-info"}`} style={{ marginBottom: 0 }}>
        {status === "APPROVED"
          ? "ℹ️ Your order is confirmed and ready for pickup soon! Seller contact details are unlocked below."
          : status === "REJECTED"
          ? "✕ Seller declined this order request. You can browse other campus listings."
          : "ℹ️ Order placed and awaiting seller confirmation."}
      </div>
    </div>
  );
}

export default function MyOrdersPage() {
  const [searchParams] = useSearchParams();
  const initialTab = searchParams.get("section") === "sales" ? "sales" : "purchases";
  const [tab, setTab] = useState(initialTab);
  const [purchases, setPurchases] = useState([]);
  const [sales, setSales] = useState([]);
  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");
  const [returnTargetId, setReturnTargetId] = useState("");
  const [returnAction, setReturnAction] = useState("Exchange");
  const [returnReason, setReturnReason] = useState("");

  useEffect(() => {
    const sec = searchParams.get("section");
    if (sec === "sales" || sec === "purchases") {
      setTab(sec);
    }
  }, [searchParams]);

  async function loadOrders() {
    const [pRes, sRes] = await Promise.all([
      apiRequest("/api/orders/my-purchases"),
      apiRequest("/api/orders/my-sales"),
    ]);
    setPurchases(pRes.orders || []);
    setSales(sRes.orders || []);
  }

  useEffect(() => {
    loadOrders().catch(() => {});
  }, []);

  async function handleSellerDecision(orderId, decision) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/orders/${orderId}/respond`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setNotice(res.message);
      loadOrders();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function handleReturnExchangeSubmit(e, orderId) {
    e.preventDefault();
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/orders/${orderId}/return-exchange`, {
        method: "POST",
        body: JSON.stringify({ action: returnAction, reason: returnReason }),
      });
      setNotice(res.message);
      setReturnTargetId("");
      setReturnReason("");
      loadOrders();
    } catch (e2) {
      setErr(e2.message);
    }
  }

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "18px" }}>
        <h1 style={{ color: "var(--navy)" }}>Track Your Order & Approvals</h1>
        <div style={{ display: "flex", gap: "8px" }}>
          <button className={`btn ${tab === "purchases" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("purchases")}>
            My Purchase Requests ({purchases.length})
          </button>
          <button className={`btn ${tab === "sales" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("sales")}>
            Incoming Seller Requests ({sales.length})
          </button>
        </div>
      </div>

      {notice && <div className="alert alert-success">{notice}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      {tab === "purchases" && (
        <div style={{ display: "grid", gap: "16px" }}>
          {purchases.length === 0 ? (
            <div className="card">No purchase or rental requests placed yet.</div>
          ) : (
            purchases.map((ord) => (
              <div key={ord.order_id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                  <div>
                    <div style={{ fontSize: "0.82rem", color: "var(--blue)", fontWeight: 700 }}>{ord.order_id}</div>
                    <h3 style={{ color: "var(--navy)" }}>{ord.product?.product_name}</h3>
                    <div style={{ fontSize: "0.88rem", color: "var(--muted)" }}>
                      Seller: {ord.seller_name} • Type: {ord.transaction_type || "Buy"}{ord.rental_period ? ` (${ord.rental_period})` : ""} • Price: ₹{Math.round(ord.product?.expected_price || 0)}
                    </div>
                  </div>
                  <span className={`badge ${ord.order_status === "APPROVED" ? "badge-ok" : ord.order_status === "REJECTED" ? "badge-err" : "badge-warn"}`}>
                    Order Status: {ord.order_status}
                  </span>
                </div>

                <OrderTimeline status={ord.order_status} />

                {ord.order_status === "APPROVED" && ord.seller_contact && (
                  <div style={{ marginTop: "14px", padding: "16px", background: "#f0fdf4", border: "1px solid #86efac", borderRadius: "12px" }}>
                    <div style={{ fontWeight: 700, color: "#166534", marginBottom: "8px" }}>
                      {ord.seller_contact.message}
                    </div>
                    <div style={{ fontSize: "0.92rem", lineHeight: 1.7 }}>
                      <div><strong>Seller Name:</strong> {ord.seller_contact.name}</div>
                      <div><strong>Student ID:</strong> {ord.seller_contact.student_id}</div>
                      <div><strong>Registered Mobile Number:</strong> {ord.seller_contact.phone}</div>
                      <div><strong>Registered Email:</strong> {ord.seller_contact.email}</div>
                    </div>
                    <div style={{ display: "flex", gap: "10px", marginTop: "12px", flexWrap: "wrap" }}>
                      <a href={`tel:${ord.seller_contact.phone}`} className="btn btn-green">📞 Contact Seller</a>
                      <a href={`mailto:${ord.seller_contact.email}?subject=Campus%20Commerce%20Order%20${ord.order_id}`} className="btn btn-navy">✉️ Email Seller</a>
                      {!ord.return_exchange_status && (
                        <button
                          type="button"
                          className="btn btn-outline"
                          onClick={() => setReturnTargetId(returnTargetId === ord.order_id ? "" : ord.order_id)}
                        >
                          🔄 Request Return / Exchange
                        </button>
                      )}
                    </div>
                    {ord.return_exchange_status && (
                      <div style={{ marginTop: "10px", fontSize: "0.86rem", color: "#0B2545", fontWeight: 700 }}>
                        🔄 {ord.return_exchange_type} Status: {ord.return_exchange_status} — Reason: {ord.return_exchange_reason}
                      </div>
                    )}
                    {returnTargetId === ord.order_id && (
                      <form onSubmit={(e) => handleReturnExchangeSubmit(e, ord.order_id)} style={{ marginTop: "12px", paddingTop: "12px", borderTop: "1px solid #86efac", display: "grid", gap: "8px" }}>
                        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                          <select className="form-control" style={{ width: "auto" }} value={returnAction} onChange={(e) => setReturnAction(e.target.value)}>
                            <option value="Exchange">Exchange Product</option>
                            <option value="Return">Return Item</option>
                          </select>
                          <input
                            className="form-control"
                            style={{ flex: 1, minWidth: "200px" }}
                            value={returnReason}
                            onChange={(e) => setReturnReason(e.target.value)}
                            placeholder="Reason for return or exchange..."
                            required
                            minLength={4}
                          />
                          <button type="submit" className="btn btn-navy">Submit Request</button>
                        </div>
                      </form>
                    )}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === "sales" && (
        <div style={{ display: "grid", gap: "14px" }}>
          {sales.length === 0 ? (
            <div className="card">No incoming buyer requests yet.</div>
          ) : (
            sales.map((ord) => (
              <div key={ord.order_id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                  <div>
                    <div style={{ fontSize: "0.82rem", color: "var(--blue)", fontWeight: 700 }}>{ord.order_id}</div>
                    <h3 style={{ color: "var(--navy)" }}>{ord.product?.product_name}</h3>
                    <div style={{ fontSize: "0.88rem", color: "var(--muted)" }}>
                      Buyer: {ord.buyer_name} ({ord.buyer_student_id}) {ord.rental_period ? `• Rental: ${ord.rental_period}` : ""}
                    </div>
                  </div>
                  <span className={`badge ${ord.order_status === "APPROVED" ? "badge-ok" : ord.order_status === "REJECTED" ? "badge-err" : "badge-warn"}`}>
                    {ord.order_status}
                  </span>
                </div>

                {ord.order_status === "PENDING" && (
                  <div style={{ marginTop: "12px", display: "flex", gap: "10px" }}>
                    <button className="btn btn-green" onClick={() => handleSellerDecision(ord.order_id, "APPROVE")}>APPROVE ORDER</button>
                    <button className="btn btn-red" onClick={() => handleSellerDecision(ord.order_id, "REJECT")}>REJECT ORDER</button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
