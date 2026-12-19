import { useState } from "react";
import { Link } from "react-router-dom";
import ProductCard from "../components/ProductCard";
import { apiRequest } from "../services/api";

export default function TrustAssistantPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searched, setSearched] = useState(false);
  const [buyingId, setBuyingId] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const [messages, setMessages] = useState([
    {
      role: "bot",
      text: "Hello! I'm your Campus Smart Assistant. Ask me to find items ('calculator', 'python book', 'kettle') or explain Buying, Selling, Exchanging, and Renting.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  async function handleSmartSearch(e) {
    e.preventDefault();
    const q = searchQuery.trim();
    setError("");
    const res = await apiRequest(`/api/products?q=${encodeURIComponent(q)}`);
    setSearchResults(res.products || []);
    setSearched(true);
  }

  async function handleBuyNow(p) {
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
      setNotice(`${res.message} Approval email (${res.email_log?.delivery_status || "LOGGED"}) sent to owner ${p.seller_name}.`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBuyingId("");
    }
  }

  async function handleChat(e) {
    e.preventDefault();
    const msg = input.trim();
    if (!msg) return;
    setMessages((prev) => [...prev, { role: "user", text: msg }]);
    setInput("");
    setSending(true);
    try {
      const res = await apiRequest("/api/ai/chat", {
        method: "POST",
        body: JSON.stringify({ message: msg }),
      });
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: res.reply, products: res.matched_products || [] },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "bot", text: err.message }]);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="container">
      <h1 style={{ color: "var(--navy)", marginBottom: "6px" }}>Smart Search & Campus Assistant</h1>
      <p style={{ color: "var(--muted)", marginBottom: "18px" }}>
        Search second-hand campus products quickly by keyword, brand, or category, and chat with the Smart Assistant.
      </p>

      {notice && (
        <div className="alert alert-success">
          {notice} <Link to="/trade?tab=orders" style={{ textDecoration: "underline", marginLeft: "6px" }}>Track Order →</Link>
        </div>
      )}
      {error && <div className="alert alert-error">{error}</div>}

      {/* Smart Search Panel */}
      <div className="card" style={{ marginBottom: "22px" }}>
        <h2 style={{ color: "var(--navy)", fontSize: "1.15rem", marginBottom: "10px" }}>🔍 Smart Search</h2>
        <form onSubmit={handleSmartSearch} style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <input
            className="form-control"
            style={{ flex: 1, minWidth: "240px" }}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by product name, brand, category, or description..."
          />
          <button type="submit" className="btn btn-navy">Smart Search</button>
          <Link to="/marketplace" className="btn btn-outline">Browse All Items</Link>
        </form>

        {searched && (
          <div style={{ marginTop: "16px" }}>
            {searchResults.length === 0 ? (
              <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>No matching items found for "{searchQuery}".</p>
            ) : (
              <div className="grid-4">
                {searchResults.map((p) => (
                  <ProductCard
                    key={p.product_id}
                    product={p}
                    buyingId={buyingId}
                    onBuyNow={handleBuyNow}
                    onAddedToCart={(prod) => setNotice(`🛒 Added "${prod.product_name}" to your Cart!`)}
                  />
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Campus Smart Assistant */}
      <div className="card">
        <h2 style={{ color: "var(--navy)", fontSize: "1.15rem", marginBottom: "10px" }}>✨ Campus Smart Assistant</h2>
        <div style={{ height: "340px", overflowY: "auto", background: "#f8fafc", border: "1px solid var(--border)", borderRadius: "12px", padding: "12px", display: "flex", flexDirection: "column", gap: "8px", marginBottom: "12px" }}>
          {messages.map((m, idx) => (
            <div
              key={idx}
              style={{
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                background: m.role === "user" ? "var(--navy)" : "var(--white)",
                color: m.role === "user" ? "var(--white)" : "var(--text)",
                border: m.role === "bot" ? "1px solid var(--border)" : "none",
                padding: "9px 12px",
                borderRadius: "12px",
                maxWidth: "88%",
                fontSize: "0.86rem",
                whiteSpace: "pre-line",
              }}
            >
              {m.text}
              {m.products && m.products.length > 0 && (
                <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginTop: "8px" }}>
                  {m.products.map((p) => (
                    <Link
                      key={p.product_id}
                      to={`/products/${p.product_id}`}
                      className="btn btn-yellow"
                      style={{ padding: "4px 10px", fontSize: "0.76rem", borderRadius: "999px" }}
                    >
                      View {p.product_name} →
                    </Link>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
        <form onSubmit={handleChat} style={{ display: "flex", gap: "8px" }}>
          <input className="form-control" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question or search products..." required />
          <button type="submit" className="btn btn-navy" disabled={sending}>{sending ? "..." : "Send"}</button>
        </form>
      </div>
    </div>
  );
}
