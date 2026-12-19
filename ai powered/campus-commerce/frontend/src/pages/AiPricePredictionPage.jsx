import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { apiRequest } from "../services/api";

const CATEGORIES = [
  "Clothing & Fashion",
  "Stationery & Study Supplies",
  "Electronics & Gadgets",
  "Books & Educational Materials",
  "Hostel Essentials",
  "Sports & Fitness",
  "Bags & Accessories",
];

const QUICK_ITEMS = [
  { label: "Scientific Calculator", name: "Scientific Calculator", category: "Stationery & Study Supplies", original_price: 900, seller_price: 450, condition: "Very Good" },
  { label: "Engineering Textbooks", name: "Engineering Textbooks", category: "Books & Educational Materials", original_price: 800, seller_price: 350, condition: "Good" },
  { label: "Student Laptop", name: "Student Coding Laptop", category: "Electronics & Gadgets", original_price: 45000, seller_price: 25000, condition: "Very Good" },
  { label: "Electric Kettle", name: "1.5L Electric Kettle", category: "Hostel Essentials", original_price: 1000, seller_price: 450, condition: "Good" },
  { label: "College Backpack", name: "College Backpack (32L)", category: "Bags & Accessories", original_price: 1200, seller_price: 450, condition: "Good" },
  { label: "Badminton Racket", name: "Badminton Racket", category: "Sports & Fitness", original_price: 1000, seller_price: 400, condition: "Very Good" },
  { label: "Winter Hoodie", name: "Winter Campus Hoodie", category: "Clothing & Fashion", original_price: 1500, seller_price: 650, condition: "Like New" },
];

export default function AiPricePredictionPage() {
  const navigate = useNavigate();
  const { student } = useAuth();
  const { addToCart, isInCart } = useCart();

  const [item, setItem] = useState({
    product_name: "Scientific Calculator",
    category: "Stationery & Study Supplies",
    condition: "Very Good",
    original_price: 900,
    seller_price: 450,
  });
  const [campusProducts, setCampusProducts] = useState([]);
  const [selectedCampusProduct, setSelectedCampusProduct] = useState(null);
  const [recs, setRecs] = useState([]);
  const [buyingNow, setBuyingNow] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/api/products?only_available=true&sort=discount")
      .then((res) => setCampusProducts(res.products || []))
      .catch(() => {});

    apiRequest("/api/ai/recommendations?limit=4")
      .then((res) => setRecs(res.recommendations || []))
      .catch(() => {});
  }, []);

  function selectQuickItem(q) {
    setSelectedCampusProduct(null);
    setNotice("");
    setItem({
      product_name: q.name,
      category: q.category,
      condition: q.condition,
      original_price: q.original_price,
      seller_price: q.seller_price,
    });
  }

  function selectCampusProduct(productId) {
    const p = campusProducts.find((x) => x.product_id === productId);
    if (!p) {
      setSelectedCampusProduct(null);
      return;
    }
    setSelectedCampusProduct(p);
    setNotice("");
    setItem({
      product_name: p.product_name,
      category: p.category,
      condition: p.condition,
      original_price: Math.round(p.original_price || p.expected_price || 0),
      seller_price: Math.round(p.expected_price || 0),
    });
  }

  async function handleBuySelectedProduct() {
    if (!selectedCampusProduct) return;
    setError("");
    setNotice("");
    setBuyingNow(true);
    try {
      const res = await apiRequest("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          product_id: selectedCampusProduct.product_id,
          ...(selectedCampusProduct.listing_type === "Rent" ? { rental_period: "1 Week" } : {}),
        }),
      });
      setNotice(`${res.message} Approval email (${res.email_log?.delivery_status || "LOGGED"}) sent to owner.`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBuyingNow(false);
    }
  }

  const origVal = Math.max(0, Math.round(Number(item.original_price) || 0));
  const sellerVal = Math.max(0, Math.round(Number(item.seller_price) || 0));
  const savingsAmt = Math.max(0, origVal - sellerVal);
  const savingsPct = origVal > sellerVal ? Math.round((savingsAmt / origVal) * 100) : 0;

  return (
    <div className="container">
      <h1 style={{ color: "var(--navy)", marginBottom: "6px" }}>Original Price vs Seller Price Comparison</h1>
      <p style={{ color: "var(--muted)", marginBottom: "18px" }}>
        Compare brand-new Original Price against Second-Hand Campus Seller Prices so students clearly see how much they save.
      </p>

      {notice && (
        <div className="alert alert-success">
          {notice} <Link to="/trade?tab=orders" style={{ textDecoration: "underline", marginLeft: "6px" }}>Track in My Orders →</Link>
        </div>
      )}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid-2" style={{ marginBottom: "28px" }}>
        <div className="card">
          <h2 style={{ color: "var(--navy)", fontSize: "1.15rem", marginBottom: "10px" }}>Select or Enter Item Prices</h2>

          <div style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--navy)", marginBottom: "6px" }}>
            Quick Campus Second-Hand Examples:
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "14px" }}>
            {QUICK_ITEMS.map((q) => (
              <button
                key={q.label}
                type="button"
                className="btn btn-outline"
                style={{ padding: "5px 10px", fontSize: "0.78rem" }}
                onClick={() => selectQuickItem(q)}
              >
                {q.label}
              </button>
            ))}
          </div>

          {campusProducts.length > 0 && (
            <div className="form-group">
              <label>Compare Any Live Campus Listing</label>
              <select
                className="form-control"
                value={selectedCampusProduct?.product_id || ""}
                onChange={(e) => selectCampusProduct(e.target.value)}
              >
                <option value="">— Choose a live product to compare & buy —</option>
                {campusProducts.map((p) => (
                  <option key={p.product_id} value={p.product_id}>
                    {p.product_name} — Original ₹{Math.round(p.original_price)} → Seller ₹{Math.round(p.expected_price)}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
            <div className="form-group" style={{ gridColumn: "1 / -1" }}>
              <label>Product Name</label>
              <input
                className="form-control"
                value={item.product_name}
                onChange={(e) => setItem({ ...item, product_name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>Category</label>
              <select className="form-control" value={item.category} onChange={(e) => setItem({ ...item, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Condition</label>
              <select className="form-control" value={item.condition} onChange={(e) => setItem({ ...item, condition: e.target.value })}>
                <option>Like New</option><option>Very Good</option><option>Good</option><option>Used</option>
              </select>
            </div>
            <div className="form-group">
              <label>Original Price (₹)</label>
              <input
                type="number"
                min="1"
                className="form-control"
                value={item.original_price}
                onChange={(e) => setItem({ ...item, original_price: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>Seller Second-Hand Price (₹)</label>
              <input
                type="number"
                min="1"
                className="form-control"
                value={item.seller_price}
                onChange={(e) => setItem({ ...item, seller_price: e.target.value })}
              />
            </div>
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
            <h3 style={{ color: "var(--navy)" }}>Original Price vs Seller Price</h3>
            {savingsPct > 0 && <span className="badge badge-ok">{savingsPct}% OFF</span>}
          </div>

          <div style={{ marginBottom: "14px" }}>
            <strong>Item:</strong> {item.product_name} ({item.category} • {item.condition})
          </div>

          {/* Clean 2-Box Original vs Seller Comparison */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", textAlign: "center", marginBottom: "14px" }}>
            <div style={{ padding: "16px", borderRadius: "12px", background: "#f8fafc", border: "1px solid var(--border)" }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>
                ORIGINAL PRICE (NEW)
              </div>
              <div style={{ fontSize: "1.55rem", fontWeight: 700, textDecoration: origVal > sellerVal ? "line-through" : "none", color: "var(--muted)" }}>
                ₹{origVal}
              </div>
            </div>

            <div style={{ padding: "16px", borderRadius: "12px", background: "#eff6ff", border: "2px solid #2563eb" }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "#1d4ed8", marginBottom: "4px" }}>
                SELLER SECOND-HAND PRICE
              </div>
              <div style={{ fontSize: "1.75rem", fontWeight: 800, color: "#0f3566" }}>
                ₹{sellerVal}
              </div>
            </div>
          </div>

          <div style={{ padding: "12px", borderRadius: "10px", background: "#dcfce7", border: "1px solid #86efac", color: "#166534", fontWeight: 700, textAlign: "center", marginBottom: "14px" }}>
            {savingsAmt > 0
              ? `🎉 You Save ₹${savingsAmt} (${savingsPct}% OFF Original Price!)`
              : "Compare Original vs Seller Price above."}
          </div>

          {/* Savings Meter */}
          <div style={{ marginBottom: "16px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", color: "var(--muted)", marginBottom: "4px" }}>
              <span>Buyer Savings vs New Item</span>
              <strong>{savingsPct}% Saved</strong>
            </div>
            <div style={{ height: "10px", background: "#e2e8f0", borderRadius: "999px", overflow: "hidden" }}>
              <div style={{ height: "100%", width: `${Math.min(100, savingsPct)}%`, background: "#16a34a" }} />
            </div>
          </div>

          {selectedCampusProduct && selectedCampusProduct.seller_student_id !== student?.student_id && selectedCampusProduct.availability_status === "AVAILABLE" ? (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
              <button
                type="button"
                className="btn btn-yellow"
                onClick={() => {
                  if (isInCart(selectedCampusProduct.product_id)) {
                    navigate("/trade?tab=cart");
                  } else {
                    addToCart(selectedCampusProduct);
                    setNotice(`🛒 Added "${selectedCampusProduct.product_name}" to your Cart!`);
                  }
                }}
              >
                {isInCart(selectedCampusProduct.product_id) ? "✓ Go to Cart" : "🛒 Add to Cart"}
              </button>
              <button
                type="button"
                className="btn btn-navy"
                disabled={buyingNow}
                onClick={handleBuySelectedProduct}
              >
                {buyingNow ? "Sending Email..." : "⚡ Buy Now (Email Owner)"}
              </button>
            </div>
          ) : (
            <Link to="/marketplace" className="btn btn-navy" style={{ width: "100%" }}>
              Browse All Campus Deals →
            </Link>
          )}
        </div>
      </div>

      {/* Live Campus Comparison Table */}
      <div className="card" style={{ marginBottom: "24px" }}>
        <h2 style={{ color: "var(--navy)", fontSize: "1.18rem", marginBottom: "12px" }}>
          Top Campus Deals — Original vs Seller Price
        </h2>
        <table className="table">
          <thead>
            <tr>
              <th>Product</th>
              <th>Condition</th>
              <th>Original Price</th>
              <th>Seller Price</th>
              <th>You Save</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {campusProducts.slice(0, 10).map((p) => {
              const op = Math.round(p.original_price || 0);
              const sp = Math.round(p.expected_price || 0);
              const sv = Math.max(0, op - sp);
              const pct = op > sp ? Math.round((sv / op) * 100) : 0;
              return (
                <tr key={p.product_id}>
                  <td>
                    <Link to={`/products/${p.product_id}`} style={{ fontWeight: 700, color: "var(--navy)" }}>
                      {p.product_name}
                    </Link>
                    <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>{p.category}</div>
                  </td>
                  <td><span className="badge badge-warn">{p.condition}</span></td>
                  <td style={{ textDecoration: "line-through", color: "var(--muted)" }}>₹{op}</td>
                  <td style={{ fontWeight: 800, color: "#0f3566" }}>₹{sp}</td>
                  <td><span className="badge badge-ok">Save ₹{sv} ({pct}% OFF)</span></td>
                  <td>
                    <Link to={`/products/${p.product_id}`} className="btn btn-navy" style={{ padding: "5px 12px", fontSize: "0.8rem" }}>
                      Buy / View
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {recs.length > 0 && (
        <div className="card">
          <h2 style={{ color: "var(--navy)", fontSize: "1.18rem", marginBottom: "14px" }}>
            ✨ Recommended For You
          </h2>
          <div className="grid-4">
            {recs.map((p) => {
              const op = Math.round(p.original_price || p.expected_price || 0);
              const sp = Math.round(p.expected_price || 0);
              const pct = op > sp ? Math.round(((op - sp) / op) * 100) : 0;
              return (
                <div key={p.product_id} className="product-card">
                  <div className="product-img-box" style={{ height: "145px" }}>
                    {pct > 0 && (
                      <span className="badge" style={{ position: "absolute", top: 10, left: 10, background: "#16a34a", color: "#fff" }}>
                        {pct}% OFF
                      </span>
                    )}
                    <img src={p.product_image} alt={p.product_name} />
                  </div>
                  <div style={{ padding: "12px", display: "flex", flexDirection: "column", flex: 1 }}>
                    <div style={{ fontWeight: 700, color: "var(--navy)", marginBottom: "4px" }}>{p.product_name}</div>
                    <div style={{ marginBottom: "10px" }}>
                      <span style={{ fontWeight: 800, color: "#0f3566" }}>₹{sp}</span>{" "}
                      {op > sp && <small style={{ textDecoration: "line-through", color: "var(--muted)" }}>₹{op}</small>}
                    </div>
                    <Link to={`/products/${p.product_id}`} className="btn btn-navy" style={{ width: "100%", marginTop: "auto" }}>
                      View Details
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
