import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import ExchangeTermsModal from "../components/ExchangeTermsModal";
import { apiRequest } from "../services/api";

export default function ProductDetailsPage() {
  const { productId } = useParams();
  const { student } = useAuth();
  const { addToCart, isInCart } = useCart();
  const navigate = useNavigate();
  const [product, setProduct] = useState(null);
  const [activeImage, setActiveImage] = useState("");
  const [rentalPeriod, setRentalPeriod] = useState("1 Week");
  const [reportSubject, setReportSubject] = useState("");
  const [reportDesc, setReportDesc] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const [showTerms, setShowTerms] = useState(false);

  useEffect(() => {
    apiRequest(`/api/products/${productId}`)
      .then((res) => {
        setProduct(res.product);
        setActiveImage(res.product?.product_image || "");
      })
      .catch((e) => setErr(e.message));
  }, [productId]);

  async function handleOrder() {
    setErr("");
    setMsg("");
    setLoading(true);
    try {
      const payload = {
        product_id: product.product_id,
        ...(product.listing_type === "Rent" ? { rental_period: rentalPeriod } : {}),
      };
      const res = await apiRequest("/api/orders", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      const emailStatus = res.email_log?.delivery_status || "LOGGED";
      setMsg(
        `${res.message} Email notification (${emailStatus}) with [APPROVE ORDER] / [REJECT ORDER] links was sent to the owner's registered email. Waiting for seller approval.`
      );
      setProduct({ ...product, availability_status: "PENDING_APPROVAL" });
    } catch (e) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleReport(e) {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      const res = await apiRequest("/api/complaints", {
        method: "POST",
        body: JSON.stringify({
          target_type: "product",
          target_id: product.product_id,
          subject: reportSubject,
          description: reportDesc,
        }),
      });
      setMsg(res.message);
      setReportSubject("");
      setReportDesc("");
    } catch (e2) {
      setErr(e2.message);
    }
  }

  if (!product) {
    return (
      <div className="container">
        <div className="card">{err || "Loading product details..."}</div>
      </div>
    );
  }

  const isOwner = student?.student_id === product.seller_student_id;

  return (
    <div className="container">
      <Link to="/marketplace" style={{ color: "var(--navy)", fontWeight: 700, display: "inline-block", marginBottom: "14px" }}>
        ← Back to Browse & Search
      </Link>

      {msg && (
        <div className="alert alert-success">
          {msg} <Link to="/orders" style={{ textDecoration: "underline", marginLeft: "8px" }}>View in My Orders</Link>
        </div>
      )}
      {err && <div className="alert alert-error">{err}</div>}

      <div className="grid-2">
        <div className="card">
          <div style={{ background: "#f8fafc", borderRadius: "12px", padding: "24px", textAlign: "center", marginBottom: "18px" }}>
            <img src={activeImage || product.product_image} alt={product.product_name} style={{ maxWidth: "100%", maxHeight: "300px", objectFit: "contain" }} />
            {Array.isArray(product.product_images) && product.product_images.length > 1 && (
              <div style={{ display: "flex", gap: "8px", justifyContent: "center", marginTop: "12px", flexWrap: "wrap" }}>
                {product.product_images.map((imgUrl, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setActiveImage(imgUrl)}
                    style={{
                      border: activeImage === imgUrl ? "2px solid var(--blue)" : "1px solid var(--border)",
                      borderRadius: "8px",
                      padding: "2px",
                      background: "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <img src={imgUrl} alt={`View ${idx + 1}`} style={{ width: "48px", height: "48px", objectFit: "cover", borderRadius: "6px" }} />
                  </button>
                ))}
              </div>
            )}
          </div>

          <div style={{ display: "flex", gap: "8px", marginBottom: "10px", flexWrap: "wrap" }}>
            <span className="badge badge-navy">{product.category}</span>
            <span className="badge badge-warn">{product.condition}</span>
            <span className="badge badge-navy">{product.listing_type}</span>
            <span className={`badge ${product.availability_status === "AVAILABLE" ? "badge-ok" : "badge-err"}`}>
              {product.availability_status}
            </span>
          </div>

          <h1 style={{ color: "var(--navy)", marginBottom: "10px" }}>{product.product_name}</h1>

          {(() => {
            const sellerP = Math.round(product.expected_price || 0);
            const origP = Math.round(product.original_price || sellerP);
            const saveP = Math.max(0, origP - sellerP);
            const pctOff = origP > sellerP ? Math.round((saveP / origP) * 100) : 0;
            return (
              <div style={{ padding: "14px", background: "#f8fafc", border: "1px solid var(--border)", borderRadius: "12px", marginBottom: "14px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                  <span style={{ fontSize: "0.78rem", fontWeight: 800, color: "var(--navy)", textTransform: "uppercase", letterSpacing: "0.4px" }}>
                    Second-Hand Price Comparison
                  </span>
                  {pctOff > 0 && <span className="badge badge-ok">{pctOff}% OFF</span>}
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px", textAlign: "center", marginBottom: "10px" }}>
                  <div style={{ background: "#fff", padding: "10px", borderRadius: "8px", border: "1px solid var(--border)" }}>
                    <div style={{ fontSize: "0.74rem", color: "var(--muted)", fontWeight: 700 }}>ORIGINAL PRICE (NEW)</div>
                    <div style={{ fontSize: "1.22rem", fontWeight: 700, textDecoration: origP > sellerP ? "line-through" : "none", color: "var(--muted)" }}>
                      ₹{origP}
                    </div>
                  </div>
                  <div style={{ background: "#eff6ff", padding: "10px", borderRadius: "8px", border: "2px solid #2563eb" }}>
                    <div style={{ fontSize: "0.74rem", color: "#1d4ed8", fontWeight: 700 }}>SELLER PRICE</div>
                    <div style={{ fontSize: "1.38rem", fontWeight: 800, color: "#0f3566" }}>
                      ₹{sellerP}{product.listing_type === "Rent" ? "/wk" : ""}
                    </div>
                  </div>
                </div>
                <div style={{ fontSize: "0.86rem", fontWeight: 700, color: "#166534", background: "#dcfce7", padding: "7px 10px", borderRadius: "8px", textAlign: "center", marginBottom: pctOff > 0 ? "10px" : "0" }}>
                  {saveP > 0
                    ? `🎉 You save ₹${saveP} (${pctOff}% OFF Original Price!)`
                    : `Second-hand Campus Price: ₹${sellerP}`}
                </div>
                {pctOff > 0 && (
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.76rem", color: "var(--muted)", marginBottom: "4px" }}>
                      <span>Buyer Savings vs New Item</span>
                      <strong>{pctOff}% Saved</strong>
                    </div>
                    <div style={{ height: "8px", background: "#e2e8f0", borderRadius: "999px", overflow: "hidden" }}>
                      <div style={{ height: "100%", width: `${Math.min(100, pctOff)}%`, background: "#16a34a" }} />
                    </div>
                  </div>
                )}
              </div>
            );
          })()}

          <p style={{ color: "var(--muted)", fontSize: "0.86rem", marginBottom: "14px" }}>
            Age: {product.product_age_months} months • Brand: {product.brand}
          </p>

          <p style={{ marginBottom: "18px" }}>{product.description}</p>

          <div style={{ padding: "12px", background: "#f8fafc", borderRadius: "10px", border: "1px solid var(--border)", marginBottom: "18px", fontSize: "0.88rem" }}>
            <strong>Seller:</strong> {product.seller_name} ({product.seller_department} {product.seller_year}) {product.seller_verified ? "✅ Verified" : ""}<br />
            <span style={{ color: "var(--muted)" }}>
              🔒 Seller phone number and email remain private until the seller approves your request.
            </span>
          </div>

          {isOwner ? (
            <div className="alert alert-info">This is your own listing.</div>
          ) : product.availability_status !== "AVAILABLE" ? (
            <div className="alert alert-info">This item is currently {product.availability_status}.</div>
          ) : product.listing_type === "Exchange" ? (
            <button type="button" className="btn btn-yellow" style={{ width: "100%" }} onClick={() => setShowTerms(true)}>
              🔄 Propose Product Exchange
            </button>
          ) : (
            <div>
              {product.listing_type === "Rent" && (
                <div className="form-group">
                  <label>Select Rental Period</label>
                  <select className="form-control" value={rentalPeriod} onChange={(e) => setRentalPeriod(e.target.value)}>
                    <option>3 Days</option>
                    <option>1 Week</option>
                    <option>2 Weeks</option>
                    <option>1 Month</option>
                    <option>1 Semester</option>
                  </select>
                </div>
              )}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
                <button
                  type="button"
                  className="btn btn-yellow"
                  onClick={() => {
                    if (isInCart(product.product_id)) {
                      navigate("/trade?tab=cart");
                    } else {
                      addToCart(product);
                      setMsg(`🛒 Added "${product.product_name}" to your Cart!`);
                    }
                  }}
                >
                  {isInCart(product.product_id) ? "✓ Go to Cart" : "🛒 Add to Cart"}
                </button>
                <button type="button" className="btn btn-navy" onClick={handleOrder} disabled={loading}>
                  {loading
                    ? "Sending Request..."
                    : product.listing_type === "Rent"
                    ? `Request Rental (${rentalPeriod})`
                    : "⚡ Buy Now (Email Owner)"}
                </button>
              </div>
              <button
                type="button"
                className="btn btn-outline"
                style={{ width: "100%", marginTop: "8px" }}
                onClick={() => setShowTerms(true)}
              >
                🔄 Exchange This Item
              </button>
            </div>
          )}
          <ExchangeTermsModal
            open={showTerms}
            productName={product.product_name}
            onClose={() => setShowTerms(false)}
            onAccept={() => {
              setShowTerms(false);
              navigate(`/exchange?target=${product.product_id}`);
            }}
          />
        </div>

        <div className="card">
          <h3 style={{ color: "var(--navy)", marginBottom: "10px" }}>🚩 Report Problematic Content</h3>
          <p style={{ color: "var(--muted)", fontSize: "0.85rem", marginBottom: "12px" }}>
            Spot a fake price, prohibited item, or suspicious listing? Flag it for Campus Admin review.
          </p>
          <form onSubmit={handleReport}>
            <div className="form-group">
              <label>Reason</label>
              <input className="form-control" value={reportSubject} onChange={(e) => setReportSubject(e.target.value)} placeholder="e.g. Misleading details or fake price" required />
            </div>
            <div className="form-group">
              <label>Details</label>
              <textarea className="form-control" rows={3} value={reportDesc} onChange={(e) => setReportDesc(e.target.value)} placeholder="Explain the issue..." required />
            </div>
            <button type="submit" className="btn btn-outline" style={{ width: "100%" }}>Submit Report to Admin</button>
          </form>
        </div>
      </div>
    </div>
  );
}
