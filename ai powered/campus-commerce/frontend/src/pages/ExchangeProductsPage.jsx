import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

export default function ExchangeProductsPage() {
  const { student } = useAuth();
  const location = useLocation();
  const preselectedTarget = new URLSearchParams(location.search).get("target") || "";

  const [exchangeListings, setExchangeListings] = useState([]);
  const [myListings, setMyListings] = useState([]);
  const [exchanges, setExchanges] = useState({ all: [], pending: [], approved: [], rejected: [] });
  const [tab, setTab] = useState("listings");

  const [targetId, setTargetId] = useState(preselectedTarget);
  const [offeredId, setOfferedId] = useState("");
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");

  const [showOfferModal, setShowOfferModal] = useState(false);
  const [myProductsLoading, setMyProductsLoading] = useState(true);
  const [myProductsError, setMyProductsError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function fetchMyUploadedProducts() {
    setMyProductsLoading(true);
    setMyProductsError("");
    try {
      const myRes = await apiRequest("/api/products/my");
      const currentSid = student?.student_id;
      const filteredMine = (myRes.products || []).filter(
        (p) => !currentSid || p.seller_student_id === currentSid
      );
      filteredMine.sort((a, b) => {
        const aAvail = a.availability_status === "AVAILABLE" ? 0 : 1;
        const bAvail = b.availability_status === "AVAILABLE" ? 0 : 1;
        return aAvail - bAvail;
      });
      setMyListings(filteredMine);
      if (offeredId && !filteredMine.some((p) => p.product_id === offeredId)) {
        setOfferedId("");
      }
      return filteredMine;
    } catch (e) {
      setMyProductsError(e.message || "Failed to load your uploaded products.");
      return [];
    } finally {
      setMyProductsLoading(false);
    }
  }

  async function refresh() {
    const [mRes, _, exRes] = await Promise.all([
      apiRequest("/api/products?only_available=true&exclude_self=true"),
      fetchMyUploadedProducts(),
      apiRequest("/api/exchanges/my"),
    ]);
    setExchangeListings(mRes.products || []);
    setExchanges(exRes);
  }

  useEffect(() => {
    refresh().catch((e) => setErr(e.message || "Failed to load exchange data."));
  }, [student?.student_id]);

  useEffect(() => {
    if (preselectedTarget) {
      setTargetId(preselectedTarget);
    }
  }, [preselectedTarget]);

  function handleOpenOfferSelector() {
    setShowOfferModal(true);
    fetchMyUploadedProducts();
  }

  async function handlePropose(e) {
    e.preventDefault();
    setErr("");
    setNotice("");
    if (!offeredId) {
      setErr("Please select one of your uploaded products to exchange.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiRequest("/api/exchanges", {
        method: "POST",
        body: JSON.stringify({
          requested_product_id: targetId,
          offered_product_id: offeredId,
          message,
        }),
      });
      setNotice(res.message);
      setMessage("");
      setOfferedId("");
      await refresh();
      setTab("pending");
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRespond(exchangeId, decision) {
    setErr("");
    try {
      const res = await apiRequest(`/api/exchanges/${exchangeId}/respond`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setNotice(res.message);
      refresh();
    } catch (e2) {
      setErr(e2.message);
    }
  }

  const selectedOfferedProduct = myListings.find((p) => p.product_id === offeredId) || null;

  const listMap = {
    pending: exchanges.pending,
    approved: exchanges.approved,
    rejected: exchanges.rejected,
  };

  return (
    <div className="container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "18px" }}>
        <h1 style={{ color: "var(--navy)" }}>Product Exchange Center</h1>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <button className={`btn ${tab === "listings" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("listings")}>Exchange Listings</button>
          <button className={`btn ${tab === "mine" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("mine")}>My Exchange Listings</button>
          <button className={`btn ${tab === "pending" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("pending")}>Pending Exchanges ({exchanges.pending.length})</button>
          <button className={`btn ${tab === "approved" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("approved")}>Approved Exchanges ({exchanges.approved.length})</button>
          <button className={`btn ${tab === "rejected" ? "btn-navy" : "btn-outline"}`} onClick={() => setTab("rejected")}>Rejected Exchanges ({exchanges.rejected.length})</button>
        </div>
      </div>

      {notice && <div className="alert alert-success">{notice}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      {tab === "listings" && (
        <div className="grid-2">
          <div className="grid-4" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(210px, 1fr))" }}>
            {exchangeListings.filter((p) => p.seller_student_id !== student?.student_id).map((p) => (
              <div key={p.product_id} className="product-card">
                <div className="product-img-box"><img src={p.product_image} alt={p.product_name} /></div>
                <div style={{ padding: "12px" }}>
                  <div style={{ fontWeight: 700, color: "var(--navy)" }}>{p.product_name}</div>
                  <div style={{ fontSize: "0.8rem", color: "var(--muted)", margin: "4px 0 10px" }}>
                    Owner: {p.seller_name} • {p.condition}
                  </div>
                  <button className="btn btn-yellow" style={{ width: "100%" }} onClick={() => setTargetId(p.product_id)}>
                    Select to Exchange
                  </button>
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={handlePropose} className="card">
            <h3 style={{ color: "var(--navy)", marginBottom: "12px" }}>Propose Exchange Request</h3>
            <div className="form-group">
              <label>Requested Product</label>
              <select className="form-control" value={targetId} onChange={(e) => setTargetId(e.target.value)} required>
                <option value="">-- Select item you want --</option>
                {exchangeListings.filter((p) => p.seller_student_id !== student?.student_id).map((p) => (
                  <option key={p.product_id} value={p.product_id}>{p.product_name} (by {p.seller_name})</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Your Offered Product</label>
              <button
                type="button"
                className="form-control"
                onClick={handleOpenOfferSelector}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "10px",
                  textAlign: "left",
                  cursor: "pointer",
                  padding: selectedOfferedProduct ? "8px 12px" : "10px 14px",
                }}
              >
                {selectedOfferedProduct ? (
                  <div style={{ display: "flex", alignItems: "center", gap: "10px", minWidth: 0 }}>
                    <img
                      src={selectedOfferedProduct.product_image}
                      alt={selectedOfferedProduct.product_name}
                      style={{ width: 38, height: 38, borderRadius: "8px", objectFit: "cover", flexShrink: 0, border: "1px solid var(--border)" }}
                    />
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.88rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {selectedOfferedProduct.product_name}
                      </div>
                      <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>
                        {selectedOfferedProduct.category} • ₹{Math.round(selectedOfferedProduct.expected_price || 0)}
                      </div>
                    </div>
                  </div>
                ) : (
                  <span style={{ color: "var(--muted)" }}>
                    {myProductsLoading
                      ? "Loading your uploaded products..."
                      : "Select one of your uploaded products to exchange"}
                  </span>
                )}
                <span style={{ color: "var(--navy)", fontWeight: 700, fontSize: "0.82rem", flexShrink: 0 }}>
                  {selectedOfferedProduct ? "Change ▾" : "Browse ▾"}
                </span>
              </button>

              {myProductsError && (
                <div className="alert alert-error" style={{ marginTop: "8px", marginBottom: 0, padding: "8px 12px", fontSize: "0.82rem" }}>
                  {myProductsError}
                </div>
              )}

              {!myProductsLoading && !myProductsError && myListings.length === 0 && (
                <p style={{ fontSize: "0.82rem", color: "#b45309", marginTop: "8px", fontWeight: 600 }}>
                  You haven't uploaded any products yet. Please upload a product first.{" "}
                  <Link to="/sell" style={{ color: "var(--blue)", textDecoration: "underline" }}>
                    Upload Product →
                  </Link>
                </p>
              )}
            </div>

            <div className="form-group">
              <label>Note to Owner</label>
              <textarea className="form-control" rows={2} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Meetup preference or note..." />
            </div>

            <button
              type="submit"
              className="btn btn-navy"
              style={{ width: "100%" }}
              disabled={!myListings.length || !offeredId || submitting}
            >
              {submitting ? "Sending Request..." : "Send Exchange Request"}
            </button>
          </form>
        </div>
      )}

      {tab === "mine" && (
        <div className="grid-4">
          {myListings.filter((p) => p.listing_type === "Exchange").map((p) => (
            <div key={p.product_id} className="product-card">
              <div className="product-img-box"><img src={p.product_image} alt={p.product_name} /></div>
              <div style={{ padding: "12px" }}>
                <div style={{ fontWeight: 700, color: "var(--navy)" }}>{p.product_name}</div>
                <span className="badge badge-ok">{p.availability_status}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {["pending", "approved", "rejected"].includes(tab) && (
        <div style={{ display: "grid", gap: "14px" }}>
          {(listMap[tab] || []).length === 0 ? (
            <div className="card">No {tab} exchange requests.</div>
          ) : (
            (listMap[tab] || []).map((ex) => (
              <div key={ex.exchange_id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
                  <div>
                    <strong>{ex.exchange_id}</strong> — {ex.requester_name} offered <strong>{ex.offered_product?.product_name}</strong> for <strong>{ex.requested_product?.product_name}</strong>
                  </div>
                  <span className={`badge ${ex.exchange_status === "APPROVED" ? "badge-ok" : ex.exchange_status === "REJECTED" ? "badge-err" : "badge-warn"}`}>
                    {ex.exchange_status}
                  </span>
                </div>

                {ex.exchange_status === "PENDING" && ex.owner_student_id === student?.student_id && (
                  <div style={{ marginTop: "12px", display: "flex", gap: "10px" }}>
                    <button className="btn btn-green" onClick={() => handleRespond(ex.exchange_id, "APPROVE")}>Approve Exchange</button>
                    <button className="btn btn-red" onClick={() => handleRespond(ex.exchange_id, "REJECT")}>Reject Exchange</button>
                  </div>
                )}

                {ex.exchange_status === "APPROVED" && ex.authorized_contacts && (
                  <div className="alert alert-success" style={{ marginTop: "12px", marginBottom: 0 }}>
                    <strong>Authorized Contacts Unlocked:</strong><br />
                    Owner: {ex.authorized_contacts.owner?.name} ({ex.authorized_contacts.owner?.student_id}) • 📱 {ex.authorized_contacts.owner?.phone} • ✉️ {ex.authorized_contacts.owner?.email}<br />
                    Requester: {ex.authorized_contacts.requester?.name} ({ex.authorized_contacts.requester?.student_id}) • 📱 {ex.authorized_contacts.requester?.phone} • ✉️ {ex.authorized_contacts.requester?.email}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {showOfferModal &&
        createPortal(
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="offered-product-modal-title"
            onClick={() => setShowOfferModal(false)}
            style={{
              position: "fixed",
              inset: 0,
              background: "rgba(8, 28, 54, 0.6)",
              backdropFilter: "blur(4px)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              padding: "20px",
              zIndex: 9999,
            }}
          >
            <div
              className="card"
              onClick={(e) => e.stopPropagation()}
              style={{
                width: "100%",
                maxWidth: "620px",
                maxHeight: "82vh",
                display: "flex",
                flexDirection: "column",
                padding: "24px",
                borderRadius: "22px",
                boxShadow: "0 24px 56px rgba(8, 28, 54, 0.28)",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "12px", marginBottom: "14px" }}>
                <div>
                  <h2 id="offered-product-modal-title" style={{ color: "var(--navy)", fontSize: "1.2rem", fontWeight: 800 }}>
                    Your Offered Product
                  </h2>
                  <p style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: "2px" }}>
                    Select one of your uploaded products ({student?.student_id}) to exchange.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowOfferModal(false)}
                  aria-label="Close"
                  style={{
                    background: "#f1f5fb",
                    border: "1px solid var(--border)",
                    borderRadius: "10px",
                    width: "34px",
                    height: "34px",
                    cursor: "pointer",
                    fontWeight: 800,
                    color: "var(--navy)",
                  }}
                >
                  ✕
                </button>
              </div>

              <div style={{ overflowY: "auto", paddingRight: "4px", display: "grid", gap: "10px" }}>
                {myProductsLoading ? (
                  <div className="alert alert-info" style={{ marginBottom: 0 }}>
                    Loading your uploaded products from campus database...
                  </div>
                ) : myProductsError ? (
                  <div className="alert alert-error" style={{ marginBottom: 0, display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
                    <span>{myProductsError}</span>
                    <button type="button" className="btn btn-outline" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={fetchMyUploadedProducts}>
                      Retry
                    </button>
                  </div>
                ) : myListings.length === 0 ? (
                  <div className="card" style={{ background: "#fffbeb", borderColor: "#fde68a", textAlign: "center", padding: "22px" }}>
                    <div style={{ fontWeight: 700, color: "#92400e", marginBottom: "8px" }}>
                      You haven't uploaded any products yet. Please upload a product first.
                    </div>
                    <Link to="/sell" className="btn btn-navy" onClick={() => setShowOfferModal(false)}>
                      📦 Upload a Product
                    </Link>
                  </div>
                ) : (
                  myListings.map((p) => {
                    const isSelected = p.product_id === offeredId;
                    return (
                      <button
                        key={p.product_id}
                        type="button"
                        onClick={() => {
                          setOfferedId(p.product_id);
                          setShowOfferModal(false);
                        }}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          gap: "12px",
                          padding: "12px 14px",
                          borderRadius: "14px",
                          border: isSelected ? "2px solid var(--navy)" : "1px solid var(--border)",
                          background: isSelected ? "#eff6ff" : "var(--white)",
                          cursor: "pointer",
                          textAlign: "left",
                          fontFamily: "inherit",
                        }}
                      >
                        <div style={{ display: "flex", alignItems: "center", gap: "12px", minWidth: 0 }}>
                          <img
                            src={p.product_image}
                            alt={p.product_name}
                            style={{
                              width: 58,
                              height: 58,
                              borderRadius: "10px",
                              objectFit: "contain",
                              background: "#f8fbff",
                              border: "1px solid var(--border)",
                              padding: "4px",
                              flexShrink: 0,
                            }}
                          />
                          <div style={{ minWidth: 0 }}>
                            <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.95rem" }}>
                              {p.product_name}
                            </div>
                            <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginTop: "2px" }}>
                              {p.category} • {p.condition}
                            </div>
                            <div style={{ fontWeight: 800, color: "var(--navy)", fontSize: "0.94rem", marginTop: "3px" }}>
                              ₹{Math.round(p.expected_price || 0)}
                            </div>
                          </div>
                        </div>

                        <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "6px", flexShrink: 0 }}>
                          <span className={`badge ${p.availability_status === "AVAILABLE" ? "badge-ok" : "badge-warn"}`}>
                            {p.availability_status}
                          </span>
                          <span className={`btn ${isSelected ? "btn-navy" : "btn-yellow"}`} style={{ padding: "5px 12px", fontSize: "0.78rem" }}>
                            {isSelected ? "✓ Selected" : "Select"}
                          </span>
                        </div>
                      </button>
                    );
                  })
                )}
              </div>
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}
