import { useEffect, useState } from "react";
import { apiRequest } from "../services/api";

export default function ReviewsComplaintsPage() {
  const [reviewsData, setReviewsData] = useState({ reviews: [], total: 0, avg_rating: 0, distribution: [] });
  const [products, setProducts] = useState([]);
  const [myComplaints, setMyComplaints] = useState([]);

  const [reviewForm, setReviewForm] = useState({
    product_id: "",
    transaction_type: "Buy",
    rating: 5,
    comment: "",
  });
  const [complaintForm, setComplaintForm] = useState({
    target_type: "general",
    target_id: "general",
    subject: "",
    description: "",
  });

  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const [revRes, prodRes, cmpRes] = await Promise.all([
      apiRequest("/api/reviews"),
      apiRequest("/api/products"),
      apiRequest("/api/complaints/my"),
    ]);
    setReviewsData(revRes);
    setProducts(prodRes.products || []);
    setMyComplaints(cmpRes.complaints || []);
  }

  useEffect(() => {
    refresh().catch(() => {});
  }, []);

  async function handleReviewSubmit(e) {
    e.preventDefault();
    setNotice("");
    setErr("");
    try {
      const res = await apiRequest("/api/reviews", {
        method: "POST",
        body: JSON.stringify({
          product_id: reviewForm.product_id || null,
          transaction_type: reviewForm.transaction_type,
          rating: Number(reviewForm.rating),
          comment: reviewForm.comment,
        }),
      });
      setNotice(res.message);
      setReviewForm({ ...reviewForm, comment: "" });
      refresh();
    } catch (e2) {
      setErr(e2.message);
    }
  }

  async function handleComplaintSubmit(e) {
    e.preventDefault();
    setNotice("");
    setErr("");
    try {
      const res = await apiRequest("/api/complaints", {
        method: "POST",
        body: JSON.stringify(complaintForm),
      });
      setNotice(res.message);
      setComplaintForm({ target_type: "general", target_id: "general", subject: "", description: "" });
      refresh();
    } catch (e2) {
      setErr(e2.message);
    }
  }

  return (
    <div className="container">
      <h1 style={{ color: "var(--navy)", marginBottom: "6px" }}>Reviews, Ratings & Complaints</h1>
      <p style={{ color: "var(--muted)", marginBottom: "18px" }}>
        Share buying, selling, exchange, or rental feedback and report issues to Campus Admin.
      </p>

      {notice && <div className="alert alert-success">{notice}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      <div className="grid-2">
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: "24px", paddingBottom: "16px", borderBottom: "1px solid var(--border)", marginBottom: "16px", flexWrap: "wrap" }}>
            <div style={{ textAlign: "center" }}>
              <div style={{ fontSize: "2.6rem", fontWeight: 800, color: "var(--navy)", lineHeight: 1 }}>{reviewsData.avg_rating}</div>
              <div style={{ color: "var(--yellow)", fontSize: "1.1rem" }}>★★★★★</div>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>({reviewsData.total} Reviews)</div>
            </div>
            <div style={{ flex: 1, minWidth: "200px" }}>
              {(reviewsData.distribution || []).map((d) => (
                <div key={d.star} style={{ display: "grid", gridTemplateColumns: "36px 1fr 38px", gap: "8px", alignItems: "center", fontSize: "0.8rem", marginBottom: "4px" }}>
                  <span>{d.star} ★</span>
                  <div style={{ height: 8, background: "#e2e8f0", borderRadius: 999, overflow: "hidden" }}>
                    <div style={{ height: "100%", width: `${d.pct}%`, background: "var(--yellow)" }} />
                  </div>
                  <span>{d.pct}%</span>
                </div>
              ))}
            </div>
          </div>

          <form onSubmit={handleReviewSubmit} style={{ marginBottom: "18px", padding: "14px", background: "#f8fafc", borderRadius: "12px", border: "1px solid var(--border)" }}>
            <h3 style={{ color: "var(--navy)", marginBottom: "10px", fontSize: "1rem" }}>Write a Review</h3>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "10px" }}>
              <div className="form-group">
                <label>Product</label>
                <select className="form-control" value={reviewForm.product_id} onChange={(e) => setReviewForm({ ...reviewForm, product_id: e.target.value })}>
                  <option value="">Platform Overall</option>
                  {products.map((p) => <option key={p.product_id} value={p.product_id}>{p.product_name}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>Feedback Type</label>
                <select className="form-control" value={reviewForm.transaction_type} onChange={(e) => setReviewForm({ ...reviewForm, transaction_type: e.target.value })}>
                  <option>Buy</option><option>Sell</option><option>Exchange</option><option>Rent</option><option>Platform</option>
                </select>
              </div>
              <div className="form-group">
                <label>Rating</label>
                <select className="form-control" value={reviewForm.rating} onChange={(e) => setReviewForm({ ...reviewForm, rating: e.target.value })}>
                  <option value={5}>5 Stars ★★★★★</option>
                  <option value={4}>4 Stars ★★★★</option>
                  <option value={3}>3 Stars ★★★</option>
                  <option value={2}>2 Stars ★★</option>
                  <option value={1}>1 Star ★</option>
                </select>
              </div>
            </div>
            <div className="form-group">
              <textarea className="form-control" rows={2} value={reviewForm.comment} onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })} placeholder="Share your campus experience..." required />
            </div>
            <button type="submit" className="btn btn-navy">Submit Review</button>
          </form>

          {reviewsData.reviews.length === 0 ? (
            <p style={{ color: "var(--muted)" }}>No reviews yet. Be the first to review!</p>
          ) : (
            reviewsData.reviews.map((r) => (
              <div key={r.review_id} style={{ padding: "12px 0", borderBottom: "1px solid var(--border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.86rem" }}>
                  <strong>{r.reviewer_name}</strong>
                  <span className="badge badge-navy">{r.transaction_type} • {r.product_name}</span>
                </div>
                <div style={{ color: "var(--yellow)", fontSize: "0.95rem" }}>{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</div>
                <p style={{ fontSize: "0.88rem", color: "#334155", marginTop: "4px" }}>{r.comment}</p>
              </div>
            ))
          )}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
          <div className="card">
            <h2 style={{ color: "var(--navy)", fontSize: "1.15rem", marginBottom: "10px" }}>📢 Submit a Complaint / Report</h2>
            <form onSubmit={handleComplaintSubmit}>
              <div className="form-group">
                <label>Issue Category</label>
                <select className="form-control" value={complaintForm.target_type} onChange={(e) => setComplaintForm({ ...complaintForm, target_type: e.target.value })}>
                  <option value="general">General Platform / Meetup Issue</option>
                  <option value="product">Problematic Product Listing</option>
                  <option value="order">Order / Rental Issue</option>
                  <option value="user">User Misconduct</option>
                </select>
              </div>
              <div className="form-group">
                <label>Subject</label>
                <input className="form-control" value={complaintForm.subject} onChange={(e) => setComplaintForm({ ...complaintForm, subject: e.target.value })} placeholder="Short summary" required />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea className="form-control" rows={3} value={complaintForm.description} onChange={(e) => setComplaintForm({ ...complaintForm, description: e.target.value })} placeholder="Describe what happened..." required />
              </div>
              <button type="submit" className="btn btn-yellow" style={{ width: "100%" }}>Submit Complaint</button>
            </form>
          </div>

          <div className="card">
            <h3 style={{ color: "var(--navy)", fontSize: "1rem", marginBottom: "10px" }}>My Submitted Complaints</h3>
            {myComplaints.length === 0 ? (
              <p style={{ color: "var(--muted)", fontSize: "0.86rem" }}>No complaints submitted.</p>
            ) : (
              myComplaints.map((c) => (
                <div key={c.complaint_id} style={{ padding: "10px 0", borderBottom: "1px solid var(--border)", fontSize: "0.86rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <strong>{c.subject}</strong>
                    <span className="badge badge-warn">{c.status}</span>
                  </div>
                  <p style={{ color: "var(--muted)", marginTop: "4px" }}>{c.description}</p>
                  {c.admin_note && <p style={{ color: "var(--blue)", marginTop: "4px" }}>Admin: {c.admin_note}</p>}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
