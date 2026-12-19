import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

function formatRelativeTime(iso) {
  if (!iso) return "Recent";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return "Recent";
  const diffMin = Math.max(0, Math.floor((Date.now() - dt.getTime()) / 60000));
  if (diffMin < 1) return "Just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.floor(diffHr / 24)}d ago`;
}

export default function AdminDashboardPage() {
  const { student, logout } = useAuth();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [tab, setTab] = useState("dashboard");
  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");

  async function loadAdmin() {
    setErr("");
    try {
      const res = await apiRequest("/api/admin/overview");
      setData(res);
    } catch (e) {
      setErr(e.message);
    }
  }

  useEffect(() => {
    loadAdmin();
    const timer = setInterval(loadAdmin, 8000);
    window.addEventListener("focus", loadAdmin);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", loadAdmin);
    };
  }, []);

  async function toggleUser(sid) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/admin/users/${sid}/toggle-active`, { method: "POST" });
      setNotice(res.message);
      loadAdmin();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function verifyUser(sid) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/admin/users/${sid}/verify`, { method: "POST" });
      setNotice(res.message);
      loadAdmin();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function toggleRole(sid) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/admin/users/${sid}/toggle-role`, { method: "POST" });
      setNotice(res.message);
      loadAdmin();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function productAction(pid, action) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/admin/products/${pid}/action?action=${action}`, { method: "POST" });
      setNotice(res.message);
      loadAdmin();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function updateComplaint(cid, status, admin_note) {
    setErr("");
    setNotice("");
    try {
      const res = await apiRequest(`/api/admin/complaints/${cid}`, {
        method: "PUT",
        body: JSON.stringify({ status, admin_note }),
      });
      setNotice(res.message);
      loadAdmin();
    } catch (e) {
      setErr(e.message);
    }
  }

  if (err && !data) {
    return (
      <div className="container">
        <div className="alert alert-error">{err}</div>
      </div>
    );
  }

  if (!data) {
    return <div className="container"><div className="card">Loading Admin Dashboard...</div></div>;
  }

  const k = data.kpis;
  const sec = data.security_summary || {
    verified_users: data.users.filter((u) => u.is_verified).length,
    unverified_users: data.users.filter((u) => !u.is_verified).length,
    suspended_users: data.users.filter((u) => !u.is_active).length,
    open_complaints: data.complaints.filter((c) => c.status !== "Resolved").length,
    resolved_complaints: data.complaints.filter((c) => c.status === "Resolved").length,
    reported_listings: (data.reported_products || []).length,
  };
  const reportedProducts = data.reported_products || data.products.filter((p) => p.is_reported);
  const txTotal = k.total_orders + k.total_exchanges;

  const salesVals = [8500, 14200, 19800, Math.max(12000, k.total_sales_amount || 18500)];
  const salesLabels = ["Sep", "Oct", "Nov", "Dec"];
  const maxSale = Math.max(...salesVals, 1);
  const pts = salesVals.map((v, i) => {
    const x = 52 + i * 118;
    const y = 148 - Math.round((v / maxSale) * 105);
    return { x, y, v, label: salesLabels[i] };
  });
  const lineStr = pts.map((p) => `${p.x},${p.y}`).join(" ");
  const areaStr = `${pts[0].x},152 ${lineStr} ${pts[pts.length - 1].x},152`;

  const adminNav = [
    { key: "dashboard", icon: "📊", label: "Dashboard" },
    { key: "users", icon: "👥", label: "Manage Users" },
    { key: "products", icon: "📦", label: "Manage Products" },
    { key: "transactions", icon: "💳", label: "Transactions" },
    { key: "complaints", icon: "⚠️", label: "Complaints" },
    { key: "reported", icon: "🚩", label: `Reported Content (${reportedProducts.length})` },
    { key: "security", icon: "🛡️", label: "Platform Security" },
    { key: "reports", icon: "📈", label: "Reports" },
  ];

  const module8Controls = [
    { title: "Manage users", desc: `${k.total_users} campus accounts`, tabKey: "users", icon: "👥", tint: "#eff6ff" },
    { title: "Manage products", desc: `${k.total_listings} active listings`, tabKey: "products", icon: "📦", tint: "#fefce8" },
    { title: "Monitor transactions", desc: `${txTotal} orders & exchanges`, tabKey: "transactions", icon: "💳", tint: "#f0fdf4" },
    { title: "Review complaints", desc: `${k.total_complaints} total complaints`, tabKey: "complaints", icon: "⚠️", tint: "#fff7ed" },
    { title: "Manage reported content", desc: `${reportedProducts.length} flagged item(s)`, tabKey: "reported", icon: "🚩", tint: "#fef2f2" },
    { title: "Take appropriate action", desc: "Approve, remove, suspend or resolve", tabKey: "reported", icon: "⚡", tint: "#f5f3ff" },
  ];

  return (
    <div className="container">
      {/* Top Navy Admin Management Banner */}
      <div
        className="card"
        style={{
          background: "linear-gradient(135deg, var(--navy-deep) 0%, var(--navy) 60%, var(--navy-rich) 100%)",
          color: "var(--white)",
          padding: "22px 26px",
          marginBottom: "18px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "14px",
        }}
      >
        <div>
          <span className="badge" style={{ background: "rgba(245, 183, 0, 0.18)", color: "var(--yellow)", border: "1px solid rgba(245, 183, 0, 0.42)", marginBottom: "6px" }}>
            Admin Management • {student?.name} ({student?.student_id})
          </span>
          <h1 style={{ fontSize: "1.6rem", fontWeight: 800 }}>Admin Dashboard</h1>
          <p style={{ color: "#cbd5e1", fontSize: "0.9rem", marginTop: "3px" }}>
            Purpose: To manage the complete marketplace and maintain a safe and reliable platform.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
          <button className="btn btn-yellow" style={{ padding: "9px 16px", fontSize: "0.85rem" }} onClick={loadAdmin}>
            ↻ Refresh Live Data
          </button>
          <button
            type="button"
            className="btn"
            style={{ background: "rgba(255,255,255,0.12)", color: "#fff", border: "1px solid rgba(255,255,255,0.22)", padding: "9px 14px", fontSize: "0.85rem" }}
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            🚪 Logout
          </button>
        </div>
      </div>

      {/* Neat Full-Width Horizontal Admin Tab Bar */}
      <nav className="admin-tabs-bar" aria-label="Admin Management Sections">
        {adminNav.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`admin-tab-pill ${tab === item.key ? "active" : ""}`}
            onClick={() => setTab(item.key)}
          >
            <span>{item.icon}</span>
            <span>{item.label}</span>
          </button>
        ))}
      </nav>

      {notice && <div className="alert alert-success">{notice}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      <div style={{ display: "grid", gap: "20px" }}>
        {/* Balanced 4-Column KPI Row */}
        <div className="admin-kpi-grid">
          <div className="card admin-kpi-card">
            <div className="admin-kpi-icon" style={{ background: "#dbeafe", color: "#1d4ed8" }}>👤</div>
            <div>
              <div className="admin-kpi-label">Total Users</div>
              <div className="admin-kpi-value">{k.total_users}</div>
            </div>
          </div>

          <div className="card admin-kpi-card">
            <div className="admin-kpi-icon" style={{ background: "#fef3c7", color: "#b45309" }}>📦</div>
            <div>
              <div className="admin-kpi-label">Total Products</div>
              <div className="admin-kpi-value">{k.total_listings}</div>
            </div>
          </div>

          <div className="card admin-kpi-card">
            <div className="admin-kpi-icon" style={{ background: "#dcfce7", color: "#15803d" }}>💳</div>
            <div>
              <div className="admin-kpi-label">Total Sales</div>
              <div className="admin-kpi-value">₹{(k.total_sales_amount || 0).toLocaleString("en-IN")}</div>
            </div>
          </div>

          <div className="card admin-kpi-card">
            <div className="admin-kpi-icon" style={{ background: "#fee2e2", color: "#b91c1c" }}>🚩</div>
            <div>
              <div className="admin-kpi-label">Complaints & Flags</div>
              <div className="admin-kpi-value">{k.total_complaints + reportedProducts.length}</div>
            </div>
          </div>
        </div>

        {tab === "dashboard" && (
          <>
            {/* Symmetrical 3x2 Admin Management Controls + Full-Width Security Banner */}
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px", flexWrap: "wrap", gap: "8px" }}>
                <h2 style={{ color: "var(--navy)", fontSize: "1.14rem" }}>Admin Management Controls</h2>
                <span style={{ fontSize: "0.8rem", color: "var(--muted)", fontWeight: 600 }}>Click any module to manage directly</span>
              </div>

              <div className="admin-controls-grid">
                {module8Controls.map((feat) => (
                  <button
                    key={feat.title}
                    type="button"
                    className="admin-control-tile"
                    onClick={() => setTab(feat.tabKey)}
                  >
                    <span className="admin-control-icon" style={{ background: feat.tint }}>{feat.icon}</span>
                    <div>
                      <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.92rem" }}>{feat.title}</div>
                      <div style={{ fontSize: "0.79rem", color: "var(--muted)", marginTop: "2px" }}>{feat.desc}</div>
                    </div>
                  </button>
                ))}
              </div>

              <button
                type="button"
                className="admin-security-bar"
                onClick={() => setTab("security")}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                  <span className="admin-control-icon" style={{ background: "#dbeafe" }}>🛡️</span>
                  <div style={{ textAlign: "left" }}>
                    <div style={{ fontWeight: 800, color: "var(--navy)", fontSize: "0.94rem" }}>Maintain platform security</div>
                    <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>
                      {sec.verified_users} verified accounts • {sec.unverified_users} pending • {sec.suspended_users} suspended • System & email audit logs
                    </div>
                  </div>
                </div>
                <span className="btn btn-navy" style={{ padding: "7px 14px", fontSize: "0.8rem" }}>
                  Open Security Panel →
                </span>
              </button>
            </div>

            <div className="admin-split-grid">
              <div className="card">
                <h2 style={{ color: "var(--navy)", fontSize: "1.12rem", marginBottom: "12px" }}>Sales Overview</h2>
                <svg viewBox="0 0 460 185" style={{ width: "100%", height: "auto" }} aria-label="Sales Overview Area Chart">
                  <defs>
                    <linearGradient id="salesFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#0B2545" stopOpacity="0.24" />
                      <stop offset="100%" stopColor="#0B2545" stopOpacity="0.02" />
                    </linearGradient>
                  </defs>
                  <line x1="36" y1="20" x2="36" y2="152" stroke="#cbd5e1" strokeWidth="1.5" />
                  <line x1="36" y1="152" x2="435" y2="152" stroke="#cbd5e1" strokeWidth="1.5" />
                  <line x1="36" y1="95" x2="435" y2="95" stroke="#e2e8f0" strokeDasharray="4" />
                  <line x1="36" y1="42" x2="435" y2="42" stroke="#e2e8f0" strokeDasharray="4" />
                  <polygon points={areaStr} fill="url(#salesFill)" />
                  <polyline fill="none" stroke="#0B2545" strokeWidth="3" points={lineStr} />
                  {pts.map((p) => (
                    <g key={p.label}>
                      <circle cx={p.x} cy={p.y} r="5" fill="#F5B700" stroke="#0B2545" strokeWidth="2" />
                      <text x={p.x} y={p.y - 10} textAnchor="middle" fontSize="10.5" fill="#0B2545" fontWeight="700">
                        ₹{p.v.toLocaleString("en-IN")}
                      </text>
                      <text x={p.x} y="172" textAnchor="middle" fontSize="11" fill="#64748b">{p.label}</text>
                    </g>
                  ))}
                </svg>
              </div>

              <div className="card">
                <h2 style={{ color: "var(--navy)", fontSize: "1.12rem", marginBottom: "12px" }}>Live Marketplace Activity</h2>
                <div style={{ display: "grid", gap: "10px", maxHeight: "245px", overflowY: "auto", paddingRight: "4px" }}>
                  {(data.activity_feed || []).filter((act) => act.type !== "EMAIL_LOG").slice(0, 10).map((act, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: "10px 12px",
                        borderRadius: "12px",
                        background: "var(--surface-soft)",
                        border: "1px solid var(--border)",
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px" }}>
                        <div style={{ fontWeight: 700, color: "var(--navy)", fontSize: "0.84rem" }}>{act.title}</div>
                        <span style={{ fontSize: "0.72rem", color: "var(--muted)", flexShrink: 0 }}>{formatRelativeTime(act.timestamp)}</span>
                      </div>
                      <div style={{ fontSize: "0.76rem", color: "var(--muted)", marginTop: "3px" }}>{act.detail}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}

          {tab === "users" && (
            <div className="card" style={{ overflowX: "auto" }}>
              <h2 style={{ color: "var(--navy)", marginBottom: "12px" }}>Manage Users ({data.users.length})</h2>
              <table className="table">
                <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Verified</th><th>Status</th><th>Take Appropriate Action</th></tr></thead>
                <tbody>
                  {data.users.map((u) => (
                    <tr key={u.student_id}>
                      <td><strong>{u.student_id}</strong></td>
                      <td>{u.name}</td>
                      <td>{u.email}</td>
                      <td><span className="badge badge-navy">{u.role || "student"}</span></td>
                      <td>{u.is_verified ? "✅ Verified" : "Pending"}</td>
                      <td><span className={`badge ${u.is_active ? "badge-ok" : "badge-err"}`}>{u.is_active ? "Active" : "Suspended"}</span></td>
                      <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                        {!u.is_verified && (
                          <button className="btn btn-yellow" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => verifyUser(u.student_id)}>
                            Verify
                          </button>
                        )}
                        {u.student_id !== student?.student_id && (
                          <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => toggleRole(u.student_id)}>
                            {u.role === "admin" ? "Make Student" : "Make Admin"}
                          </button>
                        )}
                        <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => toggleUser(u.student_id)}>
                          {u.is_active ? "Suspend" : "Activate"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {tab === "products" && (
            <div className="card" style={{ overflowX: "auto" }}>
              <h2 style={{ color: "var(--navy)", marginBottom: "12px" }}>Manage Products ({data.products.length})</h2>
              <table className="table">
                <thead><tr><th>ID</th><th>Product</th><th>Category</th><th>Seller</th><th>Status</th><th>Reported</th><th>Take Appropriate Action</th></tr></thead>
                <tbody>
                  {data.products.map((p) => (
                    <tr key={p.product_id}>
                      <td><strong>{p.product_id}</strong></td>
                      <td>{p.product_name} (₹{Math.round(p.expected_price)})</td>
                      <td>{p.category}</td>
                      <td>{p.seller_student_id}</td>
                      <td>{p.listing_type} • {p.availability_status}</td>
                      <td>{p.is_reported ? <span className="badge badge-err">🚩 {p.report_reason || "Flagged"}</span> : <span className="badge badge-ok">Clean</span>}</td>
                      <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                        {p.is_reported && (
                          <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => productAction(p.product_id, "clear_report")}>
                            Clear Flag
                          </button>
                        )}
                        {!p.is_removed ? (
                          <button className="btn btn-red" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => productAction(p.product_id, "remove")}>
                            Remove
                          </button>
                        ) : (
                          <button className="btn btn-green" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => productAction(p.product_id, "restore")}>
                            Restore
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {tab === "transactions" && (
            <div className="card" style={{ overflowX: "auto" }}>
              <h2 style={{ color: "var(--navy)", marginBottom: "12px" }}>Monitor Transactions ({txTotal})</h2>
              <table className="table">
                <thead><tr><th>ID</th><th>Type</th><th>Buyer / Requester</th><th>Seller / Owner</th><th>Status</th></tr></thead>
                <tbody>
                  {data.orders.map((o) => (
                    <tr key={o.order_id}>
                      <td><strong>{o.order_id}</strong></td>
                      <td>{o.transaction_type || "Buy"} {o.rental_period ? `(${o.rental_period})` : ""}</td>
                      <td>{o.buyer_student_id}</td>
                      <td>{o.seller_student_id}</td>
                      <td>
                        <span className={`badge ${o.order_status === "APPROVED" ? "badge-ok" : o.order_status === "REJECTED" ? "badge-err" : "badge-warn"}`}>
                          {o.order_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                  {data.exchanges.map((ex) => (
                    <tr key={ex.exchange_id}>
                      <td><strong>{ex.exchange_id}</strong></td>
                      <td>Exchange</td>
                      <td>{ex.requesting_student_id}</td>
                      <td>{ex.owner_student_id}</td>
                      <td>
                        <span className={`badge ${ex.exchange_status === "APPROVED" ? "badge-ok" : ex.exchange_status === "REJECTED" ? "badge-err" : "badge-warn"}`}>
                          {ex.exchange_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {tab === "complaints" && (
            <div className="card" style={{ overflowX: "auto" }}>
              <h2 style={{ color: "var(--navy)", marginBottom: "12px" }}>Review Complaints ({data.complaints.length})</h2>
              {data.complaints.length === 0 ? (
                <p style={{ color: "var(--muted)" }}>No complaints filed yet.</p>
              ) : (
                <table className="table">
                  <thead><tr><th>Subject</th><th>Reporter</th><th>Description</th><th>Status</th><th>Take Appropriate Action</th></tr></thead>
                  <tbody>
                    {data.complaints.map((c) => (
                      <tr key={c.complaint_id}>
                        <td><strong>{c.subject}</strong><br /><small style={{ color: "var(--muted)" }}>{c.target_type}: {c.target_id}</small></td>
                        <td>{c.reporter_name} ({c.reporter_student_id})</td>
                        <td>{c.description}</td>
                        <td><span className={`badge ${c.status === "Resolved" ? "badge-ok" : "badge-warn"}`}>{c.status}</span></td>
                        <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                          <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => updateComplaint(c.complaint_id, "Under Review", "Reviewing")}>
                            Review
                          </button>
                          <button className="btn btn-green" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => updateComplaint(c.complaint_id, "Resolved", "Action taken by Admin")}>
                            Resolve
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {tab === "reported" && (
            <div className="card" style={{ overflowX: "auto" }}>
              <h2 style={{ color: "var(--navy)", marginBottom: "6px" }}>Manage Reported Content & Take Appropriate Action</h2>
              <p style={{ color: "var(--muted)", fontSize: "0.86rem", marginBottom: "14px" }}>
                Review flagged listings and problematic content reported by campus users, then clear safe flags or remove violating items.
              </p>

              {reportedProducts.length === 0 ? (
                <div className="alert alert-success" style={{ marginBottom: "14px" }}>
                  No flagged products right now. All active marketplace content is clean.
                </div>
              ) : (
                <table className="table" style={{ marginBottom: "18px" }}>
                  <thead><tr><th>Product ID</th><th>Listing</th><th>Seller</th><th>Reason Reported</th><th>Take Appropriate Action</th></tr></thead>
                  <tbody>
                    {reportedProducts.map((p) => (
                      <tr key={p.product_id}>
                        <td><strong>{p.product_id}</strong></td>
                        <td>{p.product_name} (₹{Math.round(p.expected_price)})</td>
                        <td>{p.seller_student_id}</td>
                        <td><span className="badge badge-err">🚩 {p.report_reason || "Flagged content"}</span></td>
                        <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                          <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => productAction(p.product_id, "clear_report")}>
                            Clear Flag
                          </button>
                          <button className="btn btn-red" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => productAction(p.product_id, "remove")}>
                            Remove Listing
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}

              <h3 style={{ color: "var(--navy)", fontSize: "1rem", marginBottom: "8px" }}>
                Open Content Complaints ({data.complaints.filter((c) => c.status !== "Resolved").length})
              </h3>
              {data.complaints.filter((c) => c.status !== "Resolved").length === 0 ? (
                <p style={{ color: "var(--muted)", fontSize: "0.88rem" }}>All reported complaints have been resolved.</p>
              ) : (
                <table className="table">
                  <thead><tr><th>Subject</th><th>Target</th><th>Description</th><th>Take Appropriate Action</th></tr></thead>
                  <tbody>
                    {data.complaints.filter((c) => c.status !== "Resolved").map((c) => (
                      <tr key={c.complaint_id}>
                        <td><strong>{c.subject}</strong></td>
                        <td>{c.target_type}: {c.target_id}</td>
                        <td>{c.description}</td>
                        <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                          <button className="btn btn-outline" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => updateComplaint(c.complaint_id, "Under Review", "Under review by Admin")}>
                            Mark Reviewing
                          </button>
                          <button className="btn btn-green" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => updateComplaint(c.complaint_id, "Resolved", "Resolved after Admin action")}>
                            Resolve
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          {tab === "security" && (
            <div style={{ display: "grid", gap: "18px" }}>
              <div className="card">
                <h2 style={{ color: "var(--navy)", marginBottom: "4px" }}>Maintain Platform Security</h2>
                <p style={{ color: "var(--muted)", fontSize: "0.86rem", marginBottom: "16px" }}>
                  Account verification, suspension status, and platform safety controls.
                </p>

                <div className="admin-kpi-grid">
                  <div style={{ padding: "16px", borderRadius: "14px", background: "#f0fdf4", border: "1px solid #bbf7d0" }}>
                    <div style={{ fontSize: "0.8rem", color: "#166534", fontWeight: 700 }}>Verified Accounts</div>
                    <div style={{ fontSize: "1.55rem", fontWeight: 800, color: "#15803d", marginTop: "2px" }}>{sec.verified_users}</div>
                  </div>
                  <div style={{ padding: "16px", borderRadius: "14px", background: "#fefce8", border: "1px solid #fde047" }}>
                    <div style={{ fontSize: "0.8rem", color: "#854d0e", fontWeight: 700 }}>Unverified Accounts</div>
                    <div style={{ fontSize: "1.55rem", fontWeight: 800, color: "#a16207", marginTop: "2px" }}>{sec.unverified_users}</div>
                  </div>
                  <div style={{ padding: "16px", borderRadius: "14px", background: "#fef2f2", border: "1px solid #fecaca" }}>
                    <div style={{ fontSize: "0.8rem", color: "#991b1b", fontWeight: 700 }}>Suspended Accounts</div>
                    <div style={{ fontSize: "1.55rem", fontWeight: 800, color: "#dc2626", marginTop: "2px" }}>{sec.suspended_users}</div>
                  </div>
                  <div style={{ padding: "16px", borderRadius: "14px", background: "#eff6ff", border: "1px solid #bfdbfe" }}>
                    <div style={{ fontSize: "0.8rem", color: "#1e40af", fontWeight: 700 }}>Open Complaints</div>
                    <div style={{ fontSize: "1.55rem", fontWeight: 800, color: "#1d4ed8", marginTop: "2px" }}>{sec.open_complaints}</div>
                  </div>
                </div>
              </div>

              <div className="card">
                <h3 style={{ color: "var(--navy)", fontSize: "1.02rem", marginBottom: "10px" }}>
                  Account Security Checks
                </h3>
                {data.users.filter((u) => !u.is_verified || !u.is_active).length === 0 ? (
                  <div className="alert alert-success" style={{ marginBottom: 0 }}>
                    All {sec.verified_users} campus accounts are verified and active. No suspended or unverified users require action.
                  </div>
                ) : (
                  <table className="table">
                    <thead><tr><th>ID</th><th>User</th><th>Email</th><th>Security Issue</th><th>Action</th></tr></thead>
                    <tbody>
                      {data.users.filter((u) => !u.is_verified || !u.is_active).map((u) => (
                        <tr key={u.student_id}>
                          <td><strong>{u.student_id}</strong></td>
                          <td>{u.name}</td>
                          <td>{u.email}</td>
                          <td>
                            {!u.is_verified && <span className="badge badge-warn" style={{ marginRight: "6px" }}>Unverified</span>}
                            {!u.is_active && <span className="badge badge-err">Suspended</span>}
                          </td>
                          <td style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                            {!u.is_verified && (
                              <button className="btn btn-yellow" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => verifyUser(u.student_id)}>
                                Verify
                              </button>
                            )}
                            {!u.is_active && (
                              <button className="btn btn-green" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => toggleUser(u.student_id)}>
                                Activate
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}

          {tab === "reports" && (
            <div className="card">
              <h2 style={{ color: "var(--navy)", marginBottom: "14px" }}>Platform Analytics & Reports</h2>
              <div className="grid-2">
                <div>
                  <h3 style={{ fontSize: "0.96rem", color: "var(--navy)", marginBottom: "10px" }}>Listings by Category</h3>
                  {Object.entries(data.category_breakdown || {}).map(([cat, count]) => (
                    <div key={cat} style={{ display: "grid", gridTemplateColumns: "160px 1fr 30px", gap: "8px", alignItems: "center", fontSize: "0.84rem", marginBottom: "8px" }}>
                      <span>{cat}</span>
                      <div style={{ height: 8, background: "#e2e8f0", borderRadius: 999, overflow: "hidden" }}>
                        <div style={{ height: "100%", width: `${Math.min(100, count * 16)}%`, background: "var(--navy)" }} />
                      </div>
                      <strong>{count}</strong>
                    </div>
                  ))}
                </div>
                <div>
                  <h3 style={{ fontSize: "0.96rem", color: "var(--navy)", marginBottom: "10px" }}>Live System Totals</h3>
                  <div style={{ fontSize: "0.9rem", lineHeight: 2 }}>
                    <div>• Total Reviews Posted: <strong>{k.total_reviews}</strong></div>
                    <div>• Total Complaints: <strong>{k.total_complaints}</strong></div>
                    <div>• Reported Listings: <strong>{k.reported_listings}</strong></div>
                    <div>• Emails Sent/Logged: <strong>{k.total_emails}</strong></div>
                    <div>• Smart Search Queries Logged: <strong>{k.total_searches}</strong></div>
                  </div>
                </div>
              </div>
            </div>
          )}
      </div>
    </div>
  );
}
