import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

export default function SellerApprovalPage() {
  const { student, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const params = new URLSearchParams(location.search);
  const token = params.get("token") || "";
  const type = params.get("type") || "order";
  const suggestedAction = params.get("action") || "APPROVE";
  const autoExecuted = useRef(false);

  const [info, setInfo] = useState(null);
  const [resultMsg, setResultMsg] = useState("");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    if (!token) {
      setErr("Missing secure approval token in URL.");
      setLoading(false);
      return;
    }
    const inspectUrl =
      type === "exchange"
        ? `/api/exchanges/token-info?token=${encodeURIComponent(token)}`
        : `/api/orders/token-info?token=${encodeURIComponent(token)}`;
    const respondUrl = type === "exchange" ? "/api/exchanges/respond-token" : "/api/orders/respond-token";

    apiRequest(inspectUrl)
      .then(async (res) => {
        setInfo(res);
        const statusVal = type === "exchange" ? res.exchange?.exchange_status : res.order?.order_status;
        if (!autoExecuted.current && statusVal === "PENDING" && (suggestedAction === "APPROVE" || suggestedAction === "REJECT")) {
          autoExecuted.current = true;
          setProcessing(true);
          try {
            const done = await apiRequest(respondUrl, {
              method: "POST",
              body: JSON.stringify({ token, decision: suggestedAction }),
            });
            setResultMsg(done.message);
          } catch (e2) {
            setErr(e2.message);
          } finally {
            setProcessing(false);
          }
        }
      })
      .catch((e) => setErr(e.message))
      .finally(() => setLoading(false));
  }, [token, type, suggestedAction]);

  async function handleConfirm(decision) {
    setErr("");
    setProcessing(true);
    try {
      const endpoint = type === "exchange" ? "/api/exchanges/respond-token" : "/api/orders/respond-token";
      const res = await apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify({ token, decision }),
      });
      setResultMsg(res.message);
    } catch (e) {
      setErr(e.message);
    } finally {
      setProcessing(false);
    }
  }

  function handleSwitchAccount() {
    const redirect = encodeURIComponent(location.pathname + location.search);
    logout();
    navigate(`/login?redirect=${redirect}`);
  }

  return (
    <div className="container" style={{ maxWidth: "640px" }}>
      <div className="card">
        <h1 style={{ color: "var(--navy)", marginBottom: "8px" }}>🔐 Secure Seller Approval Portal</h1>
        <p style={{ color: "var(--muted)", fontSize: "0.9rem", marginBottom: "18px" }}>
          Signed in as <strong>{student?.name}</strong> ({student?.student_id}). Protected by single-use expiring approval token.
        </p>

        {loading && <p>Validating approval token...</p>}
        {err && (
          <div className="alert alert-error">
            <div>{err}</div>
            <button
              type="button"
              onClick={handleSwitchAccount}
              className="btn btn-outline"
              style={{ marginTop: "10px", padding: "6px 14px", fontSize: "0.84rem" }}
            >
              Switch Account & Sign In as Seller →
            </button>
          </div>
        )}

        {resultMsg && (
          <div className="alert alert-success">
            <div>✓ {resultMsg}</div>
            <div style={{ fontSize: "0.84rem", marginTop: "4px", fontWeight: 500 }}>
              The buyer has been notified via email and in-app notification, and can now view your authorized contact details.
            </div>
            <div style={{ marginTop: "10px" }}>
              <Link to="/trade?tab=orders" className="btn btn-navy" style={{ padding: "6px 14px", fontSize: "0.84rem" }}>
                Go to My Orders →
              </Link>
            </div>
          </div>
        )}

        {info && !resultMsg && (
          <div>
            {type === "exchange" ? (
              <div style={{ marginBottom: "16px", padding: "14px", background: "#f8fafc", borderRadius: "10px", border: "1px solid var(--border)", lineHeight: 1.7 }}>
                <div><strong>Exchange ID:</strong> {info.exchange.exchange_id}</div>
                <div><strong>Requester:</strong> {info.exchange.requester_name}</div>
                <div><strong>Requested Item:</strong> {info.exchange.requested_product?.product_name}</div>
                <div><strong>Offered Item:</strong> {info.exchange.offered_product?.product_name}</div>
              </div>
            ) : (
              <div style={{ marginBottom: "16px", padding: "14px", background: "#f8fafc", borderRadius: "10px", border: "1px solid var(--border)", lineHeight: 1.7 }}>
                <div><strong>Order ID:</strong> {info.order.order_id}</div>
                <div><strong>Product:</strong> {info.order.product?.product_name} (₹{Math.round(info.order.product?.expected_price || 0)})</div>
                <div><strong>Buyer:</strong> {info.order.buyer_name} ({info.order.buyer_student_id})</div>
                <div><strong>Requested Action:</strong> {suggestedAction}</div>
              </div>
            )}

            <div style={{ display: "flex", gap: "10px" }}>
              <button className="btn btn-green" disabled={processing} onClick={() => handleConfirm("APPROVE")}>
                {processing ? "Processing..." : "APPROVE ORDER"}
              </button>
              <button className="btn btn-red" disabled={processing} onClick={() => handleConfirm("REJECT")}>
                REJECT ORDER
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
