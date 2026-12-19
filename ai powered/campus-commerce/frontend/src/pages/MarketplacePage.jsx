import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import ProductCard from "../components/ProductCard";
import { useCart } from "../context/CartContext";
import { apiRequest } from "../services/api";

const CATEGORY_LIST = [
  { key: "All", icon: "🏠", label: "All Categories" },
  { key: "Clothing & Fashion", icon: "👕", label: "Clothing & Fashion" },
  { key: "Stationery & Study Supplies", icon: "📐", label: "Stationery & Supplies" },
  { key: "Electronics & Gadgets", icon: "💻", label: "Electronics & Gadgets" },
  { key: "Books & Educational Materials", icon: "📚", label: "Books & Materials" },
  { key: "Hostel Essentials", icon: "🛏️", label: "Hostel Essentials" },
  { key: "Sports & Fitness", icon: "🏏", label: "Sports & Fitness" },
  { key: "Bags & Accessories", icon: "🎒", label: "Bags & Accessories" },
];

export default function MarketplacePage() {
  const { count } = useCart();
  const [searchParams, setSearchParams] = useSearchParams();

  const [products, setProducts] = useState([]);
  const [q, setQ] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "All");
  const [listingType, setListingType] = useState(searchParams.get("listing_type") || "All");
  const [condition, setCondition] = useState(searchParams.get("condition") || "All");
  const [minPrice, setMinPrice] = useState(searchParams.get("min_price") || "");
  const [maxPrice, setMaxPrice] = useState(searchParams.get("max_price") || "");
  const [sort, setSort] = useState(searchParams.get("sort") || "latest");
  const [loading, setLoading] = useState(true);
  const [buyingId, setBuyingId] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function loadProducts(override = {}) {
    setLoading(true);
    try {
      const next = {
        q: override.q !== undefined ? override.q : q,
        category: override.category !== undefined ? override.category : category,
        listing_type: override.listing_type !== undefined ? override.listing_type : listingType,
        condition: override.condition !== undefined ? override.condition : condition,
        sort: override.sort !== undefined ? override.sort : sort,
      };
      const params = new URLSearchParams({
        ...next,
        exclude_self: "true",
        only_available: "true",
      });
      const minV = override.min_price !== undefined ? override.min_price : minPrice;
      const maxV = override.max_price !== undefined ? override.max_price : maxPrice;
      if (minV !== "" && Number(minV) >= 0) params.set("min_price", minV);
      if (maxV !== "" && Number(maxV) > 0) params.set("max_price", maxV);

      const pRes = await apiRequest(`/api/products?${params.toString()}`);
      setProducts(pRes.products || []);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const urlCat = searchParams.get("category");
    if (urlCat && urlCat !== category) setCategory(urlCat);
  }, [searchParams]);

  function resetFilters() {
    setQ("");
    setCategory("All");
    setListingType("All");
    setCondition("All");
    setMinPrice("");
    setMaxPrice("");
    setSort("latest");
    setSearchParams({});
  }

  const hasActiveFilters = Boolean(
    q.trim() || category !== "All" || listingType !== "All" || condition !== "All" || minPrice !== "" || maxPrice !== "" || sort !== "latest"
  );

  useEffect(() => {
    const t = setTimeout(() => {
      loadProducts();
    }, 220);
    return () => clearTimeout(t);
  }, [q, category, listingType, condition, minPrice, maxPrice, sort]);

  async function handleQuickBuyNow(p) {
    setError("");
    setNotice("");
    setBuyingId(p.product_id);
    try {
      const res = await apiRequest("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          product_id: p.product_id,
          ...(p.listing_type === "Rent" ? { rental_period: "1 Week" } : {}),
        }),
      });
      setNotice(
        `${res.message} Approval email (${res.email_log?.delivery_status || "LOGGED"}) sent to owner ${p.seller_name}.`
      );
      setProducts((prev) => prev.filter((item) => item.product_id !== p.product_id));
    } catch (e) {
      setError(e.message);
    } finally {
      setBuyingId("");
    }
  }

  function handleCategoryClick(catKey) {
    setCategory(catKey);
    const nextParams = new URLSearchParams(searchParams);
    if (catKey === "All") nextParams.delete("category");
    else nextParams.set("category", catKey);
    setSearchParams(nextParams);
  }

  return (
    <div className="container">
      <div className="browse-layout">
        <aside className="card" style={{ padding: "16px" }}>
          <h2 style={{ fontSize: "1rem", color: "var(--navy)", marginBottom: "12px", paddingLeft: "6px" }}>
            Categories
          </h2>
          {CATEGORY_LIST.map((cat) => (
            <button
              key={cat.key}
              type="button"
              className={`cat-item ${category === cat.key ? "active" : ""}`}
              onClick={() => handleCategoryClick(cat.key)}
            >
              <span>{cat.icon}</span>
              <span>{cat.label}</span>
            </button>
          ))}
        </aside>

        <section>
          <div style={{ display: "flex", justifyContent: "flex-end", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "14px" }}>
            <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
              <Link to="/trade?tab=cart" className="btn btn-yellow">
                🛒 Cart ({count})
              </Link>
              <Link to="/trade?tab=sell" className="btn btn-navy">
                📦 Seller Upload
              </Link>
            </div>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadProducts();
            }}
            className="card"
            style={{ padding: "14px", marginBottom: "16px", display: "grid", gap: "10px" }}
          >
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
              <input
                className="form-control"
                style={{ flex: 1, minWidth: "220px" }}
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search product name, brand..."
              />
              {hasActiveFilters && (
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{ padding: "9px 14px", fontSize: "0.84rem" }}
                  onClick={resetFilters}
                >
                  ✕ Clear Filters
                </button>
              )}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(125px, 1fr))", gap: "8px", alignItems: "end" }}>
              <div>
                <label style={{ display: "block", fontSize: "0.72rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>Min Price (₹)</label>
                <input
                  type="number"
                  className="form-control"
                  value={minPrice}
                  onChange={(e) => setMinPrice(e.target.value)}
                  placeholder="Min ₹"
                  min="0"
                />
              </div>
              <div>
                <label style={{ display: "block", fontSize: "0.72rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>Max Price (₹)</label>
                <input
                  type="number"
                  className="form-control"
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  placeholder="Max ₹"
                  min="0"
                />
              </div>
              <div>
                <label style={{ display: "block", fontSize: "0.72rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>Condition</label>
                <select className="form-control" value={condition} onChange={(e) => setCondition(e.target.value)}>
                  <option value="All">All Conditions</option>
                  <option>Like New</option>
                  <option>Very Good</option>
                  <option>Good</option>
                  <option>Used</option>
                </select>
              </div>
              <div>
                <label style={{ display: "block", fontSize: "0.72rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>Listing Type</label>
                <select className="form-control" value={listingType} onChange={(e) => setListingType(e.target.value)}>
                  <option value="All">All Types</option>
                  <option value="Sell">Buy</option>
                  <option value="Exchange">Exchange</option>
                  <option value="Rent">Rent</option>
                </select>
              </div>
              <div>
                <label style={{ display: "block", fontSize: "0.72rem", fontWeight: 700, color: "var(--muted)", marginBottom: "4px" }}>Sort By</label>
                <select className="form-control" value={sort} onChange={(e) => setSort(e.target.value)}>
                  <option value="latest">Latest</option>
                  <option value="price_asc">Lowest Price</option>
                  <option value="discount">Best Discount</option>
                  <option value="popular">Most Popular</option>
                  <option value="price_desc">Highest Price</option>
                </select>
              </div>
            </div>
          </form>

          {notice && (
            <div className="alert alert-success">
              {notice}{" "}
              <Link to="/trade?tab=cart" style={{ textDecoration: "underline", marginLeft: "6px" }}>Open Cart</Link> •{" "}
              <Link to="/trade?tab=orders" style={{ textDecoration: "underline", marginLeft: "4px" }}>My Orders</Link>
            </div>
          )}
          {error && <div className="alert alert-error">{error}</div>}

          {loading ? (
            <div className="card">Loading second-hand campus products...</div>
          ) : products.length === 0 ? (
            <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
              <div>
                <div style={{ fontWeight: 700, color: "var(--navy)" }}>No products match your search or price filters.</div>
                <div style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: "3px" }}>
                  Try clearing your price range ({minPrice ? `Min ₹${minPrice}` : "Any"} – {maxPrice ? `Max ₹${maxPrice}` : "Any"}) or switching Condition/Type back to All.
                </div>
              </div>
              {hasActiveFilters && (
                <button type="button" className="btn btn-navy" onClick={resetFilters}>
                  Reset All Filters
                </button>
              )}
            </div>
          ) : (
            <div className="grid-4">
              {products.map((p) => (
                <ProductCard
                  key={p.product_id}
                  product={p}
                  buyingId={buyingId}
                  onBuyNow={handleQuickBuyNow}
                  onAddedToCart={(prod) => setNotice(`🛒 Added "${prod.product_name}" to your Cart!`)}
                />
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
