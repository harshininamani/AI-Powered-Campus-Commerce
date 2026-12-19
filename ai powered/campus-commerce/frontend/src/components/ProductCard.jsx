import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import ExchangeTermsModal from "./ExchangeTermsModal";

export default function ProductCard({
  product,
  onBuyNow,
  buyingId = "",
  onAddedToCart,
}) {
  const { student } = useAuth();
  const { addToCart, isInCart } = useCart();
  const navigate = useNavigate();
  const [showTerms, setShowTerms] = useState(false);

  const p = product;
  const isOwner = student?.student_id === p.seller_student_id;
  const available = p.availability_status === "AVAILABLE";
  const inCart = isInCart(p.product_id);

  const sellPrice = Math.round(p.expected_price || 0);
  const origPrice = Math.round(p.original_price || sellPrice);
  const aiPrice = Math.round(p.ai_predicted_price || sellPrice);
  const savings = Math.max(0, origPrice - sellPrice);
  const offPct = origPrice > sellPrice ? Math.round((savings / origPrice) * 100) : 0;

  return (
    <article className="product-card">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "6px",
          padding: "10px 12px",
          background: "#f4f7fc",
          borderBottom: "1px solid #e6eef9",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
          <span className="badge badge-navy">
            {p.listing_type === "Sell" ? "Buy" : p.listing_type}
          </span>
          {offPct > 0 && (
            <span className="badge" style={{ background: "#16a34a", color: "#fff" }}>
              {offPct}% OFF
            </span>
          )}
        </div>
        <span className={`badge ${available ? "badge-ok" : "badge-warn"}`}>
          {p.availability_status}
        </span>
      </div>

      <div className="product-img-box">
        <img src={p.product_image} alt={p.product_name} />
      </div>

      <div style={{ padding: "14px", display: "flex", flexDirection: "column", flex: 1 }}>
        <div style={{ fontSize: "0.73rem", color: "var(--blue)", fontWeight: 700, marginBottom: "2px" }}>
          {p.category}
        </div>
        <Link to={`/products/${p.product_id}`} style={{ fontWeight: 700, color: "var(--navy)", marginBottom: "6px", lineHeight: 1.3 }}>
          {p.product_name}
        </Link>

        <div style={{ display: "flex", alignItems: "baseline", gap: "8px", flexWrap: "wrap", marginBottom: "6px" }}>
          <span style={{ fontWeight: 800, color: "#0f3566", fontSize: "1.16rem" }}>
            ₹{sellPrice}{p.listing_type === "Rent" ? "/wk" : ""}
          </span>
          {origPrice > sellPrice && (
            <span style={{ textDecoration: "line-through", color: "var(--muted)", fontSize: "0.84rem" }}>
              ₹{origPrice}
            </span>
          )}
          <span className={`badge ${p.condition === "Like New" || p.condition === "New" ? "badge-ok" : "badge-warn"}`}>
            {p.condition}
          </span>
        </div>

        <div style={{ fontSize: "0.76rem", color: "var(--muted)", marginBottom: "8px" }}>
          Seller: <strong>{p.seller_name}</strong>{p.seller_department ? ` (${p.seller_department} Student)` : ""}
        </div>

        <div style={{ fontSize: "0.74rem", background: "#f0fdf4", color: "#166534", border: "1px solid #bbf7d0", borderRadius: "6px", padding: "4px 8px", marginBottom: "10px", fontWeight: 600 }}>
          {savings > 0 ? `Save ₹${savings} vs Original ₹${origPrice}` : `Second-Hand Price: ₹${sellPrice}`}
        </div>

        {!isOwner && available ? (
          <div style={{ display: "grid", gap: "6px", marginTop: "auto" }}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
              <button
                type="button"
                className="btn btn-yellow"
                style={{ padding: "7px 6px", fontSize: "0.78rem" }}
                onClick={() => {
                  if (inCart) {
                    navigate("/trade?tab=cart");
                  } else {
                    addToCart(p);
                    if (onAddedToCart) onAddedToCart(p);
                  }
                }}
              >
                {inCart ? "✓ Go Cart" : "🛒 Add Cart"}
              </button>

              {p.listing_type === "Exchange" ? (
                <button
                  type="button"
                  className="btn btn-navy"
                  style={{ padding: "7px 6px", fontSize: "0.78rem" }}
                  onClick={() => setShowTerms(true)}
                >
                  🔄 Exchange
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-navy"
                  style={{ padding: "7px 6px", fontSize: "0.78rem" }}
                  disabled={buyingId === p.product_id}
                  onClick={() => (onBuyNow ? onBuyNow(p) : navigate(`/products/${p.product_id}`))}
                >
                  {buyingId === p.product_id ? "Sending..." : p.listing_type === "Rent" ? "⏱️ Rent" : "⚡ Buy Now"}
                </button>
              )}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: p.listing_type === "Exchange" ? "1fr" : "1fr 1fr", gap: "6px" }}>
              {p.listing_type !== "Exchange" && (
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{ width: "100%", padding: "6px", fontSize: "0.78rem" }}
                  onClick={() => setShowTerms(true)}
                >
                  🔄 Exchange
                </button>
              )}
              <Link to={`/products/${p.product_id}`} className="btn btn-outline" style={{ width: "100%", padding: "6px", fontSize: "0.78rem" }}>
                View Details
              </Link>
            </div>

            <ExchangeTermsModal
              open={showTerms}
              productName={p.product_name}
              onClose={() => setShowTerms(false)}
              onAccept={() => {
                setShowTerms(false);
                navigate(`/exchange?target=${p.product_id}`);
              }}
            />
          </div>
        ) : (
          <Link to={`/products/${p.product_id}`} className="btn btn-navy" style={{ width: "100%", marginTop: "auto" }}>
            View Details
          </Link>
        )}
      </div>
    </article>
  );
}
