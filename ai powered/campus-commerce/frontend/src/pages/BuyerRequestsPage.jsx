import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

export default function BuyerRequestsPage() {
  const { student } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function loadRequests() {
    try {
      const res = await apiRequest("/api/orders/my-sales");
      setRequests(res.orders || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRequests();
    const timer = setInterval(loadRequests, 5000);
    window.addEventListener("focus", loadRequests);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", loadRequests);
    };
  }, []);

  async function handleDecision(orderId, decision, buyerName, productName) {
    setError("");
    setNotice("");
    setProcessingId(orderId);
    try {
      await apiRequest(`/api/orders/${orderId}/respond`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      if (decision === "APPROVE") {
        setNotice(
          `✓ Approved! '${productName}' is marked Ready to Sell. ${buyerName}'s Dashboard has been automatically updated with your contact details and an approval email has been sent.`
        );
      } else {
        setNotice(`Request ${orderId} was declined and the product remains AVAILABLE.`);
      }
      loadRequests();
    } catch (e) {
      setError(e.message);
    } finally {
      setProcessingId("");
    }
  }

  const pending = requests.filter((r) => r.order_status === "PENDING");
  const history = requests.filter((r) => r.order_status !== "PENDING");

  return (
    <div className="container">
      <div
        className="card"
        style={{
          background: "linear-gradient(120deg, #eff6ff 0%, #dbeafe 100%)",
          borderColor: "#93c5fd",
          marginBottom: "20px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "12px",
        }}
      >
        <div>
          <h1 style={{ color: "var(--navy)", fontSize: "1.6rem", marginBottom: "4px" }}>
            📬 Buyer Requests — Someone Wants Your Product
          </h1>
          <p style={{ color: "#1e3a8a", fontSize: "0.94rem" }}>
            Signed in as <strong>{student?.name}</strong> ({student?.student_id}). Click <strong>Approve & Ready to Sell</strong> to share your details with the buyer via website & email.
          </p>
        </div>
        <button type="button" className="btn btn-navy" onClick={loadRequests}>
          ↻ Refresh Requests
        </button>
      </div>

      {notice && <div className="alert alert-success">{notice}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: "22px" }}>
        <h2 style={{ color: "var(--navy)", fontSize: "1.18rem", marginBottom: "14px" }}>
          Waiting for Your Approval ({pending.length})
        </h2>

        {loading ? (
          <p style={{ color: "var(--muted)" }}>Checking incoming buyer requests...</p>
        ) : pending.length === 0 ? (
          <div style={{ padding: "18px", background: "#f8fafc", borderRadius: "10px", border: "1px solid var(--border)", color: "var(--muted)" }}>
            No pending buyer requests right now. When another student requests to buy your product, it will appear here automatically!
          </div>
        ) : (
          <div style={{ display: "grid", gap: "14px" }}>
            {pending.map((ord) => (
              <div
                key={ord.order_id}
                style={{
                  padding: "16px",
                  borderRadius: "12px",
                  background: "#fefce8",
                  border: "1px solid #fde047",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "16px",
                }}
              >
                <div style={{ display: "flex", gap: "14px", alignItems: "center", flexWrap: "wrap" }}>
                  {ord.product?.product_image && (
                    <img
                      src={ord.product.product_image}
                      alt={ord.product.product_name}
                      style={{ width: "76px", height: "76px", objectFit: "contain", background: "#fff", borderRadius: "10px", padding: "6px", border: "1px solid var(--border)" }}
                    />
                  )}
                  <div>
                    <span className="badge badge-warn" style={{ marginBottom: "6px" }}>
                      🔔 SOMEONE WANTS YOUR PRODUCT • {ord.order_id}
                    </span>
                    <h3 style={{ color: "var(--navy)", fontSize: "1.1rem", marginBottom: "4px" }}>
                      {ord.product?.product_name} (₹{Math.round(ord.product?.expected_price || 0)})
                    </h3>
                    <div style={{ fontSize: "0.9rem", color: "#1e293b" }}>
                      <strong>{ord.buyer_name}</strong> ({ord.buyer_student_id}) wants to {ord.transaction_type === "Rent" ? `rent (${ord.rental_period || "1 Week"})` : "buy"} this item!
                    </div>
                    {ord.buyer_contact && (
                      <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginTop: "2px" }}>
                        Buyer Email: {ord.buyer_contact.email} {ord.buyer_contact.department ? `• ${ord.buyer_contact.department}` : ""}
                      </div>
                    )}
                  </div>
                </div>

                <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-green"
                    disabled={processingId === ord.order_id}
                    onClick={() => handleDecision(ord.order_id, "APPROVE", ord.buyer_name, ord.product?.product_name)}
                  >
                    {processingId === ord.order_id ? "Approving..." : "✅ Approve & Ready to Sell"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-red"
                    disabled={processingId === ord.order_id}
                    onClick={() => handleDecision(ord.order_id, "REJECT", ord.buyer_name, ord.product?.product_name)}
                  >
                    ✕ Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
          <h2 style={{ color: "var(--navy)", fontSize: "1.15rem" }}>Approved / Past Requests ({history.length})</h2>
          <Link to="/trade?tab=mylistings" style={{ color: "var(--blue)", fontWeight: 700, fontSize: "0.86rem" }}>
            Manage My Products →
          </Link>
        </div>

        {history.length === 0 ? (
          <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>No past approved or declined requests yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "10px" }}>
            {history.map((ord) => (
              <div
                key={ord.order_id}
                style={{
                  padding: "12px 14px",
                  borderRadius: "10px",
                  background: ord.order_status === "APPROVED" ? "#f0fdf4" : "#fef2f2",
                  border: `1px solid ${ord.order_status === "APPROVED" ? "#bbf7d0" : "#fecaca"}`,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "10px",
                }}
              >
                <div>
                  <strong>{ord.product?.product_name}</strong> ({ord.order_id}) — Buyer: {ord.buyer_name} ({ord.buyer_student_id})
                </div>
                <span className={`badge ${ord.order_status === "APPROVED" ? "badge-ok" : "badge-err"}`}>
                  {ord.order_status === "APPROVED" ? "✓ APPROVED & READY TO SELL" : "REJECTED"}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
