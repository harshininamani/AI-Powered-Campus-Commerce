import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../services/api";

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState([]);

  async function loadAll() {
    const nRes = await apiRequest("/api/notifications");
    setNotifications(nRes.notifications || []);
  }

  useEffect(() => {
    loadAll().catch(() => {});
  }, []);

  async function markRead(id) {
    await apiRequest(`/api/notifications/${id}/read`, { method: "POST" });
    loadAll();
  }

  return (
    <div className="container">
      <h1 style={{ color: "var(--navy)", marginBottom: "18px" }}>Notifications</h1>

      <div className="card">
        <h2 style={{ color: "var(--navy)", fontSize: "1.15rem", marginBottom: "12px" }}>In-App Notifications</h2>
        {notifications.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No notifications yet.</p>
        ) : (
          notifications.map((n) => (
            <div key={n.notification_id} style={{ padding: "12px 0", borderBottom: "1px solid var(--border)", display: "flex", justifyContent: "space-between", gap: "10px", alignItems: "center" }}>
              <div>
                <span className="badge badge-navy" style={{ marginRight: "8px" }}>{n.notification_type}</span>
                <span>{n.message}</span>
              </div>
              <div style={{ display: "flex", gap: "6px", flexShrink: 0, alignItems: "center" }}>
                {n.notification_type === "NEW_ORDER_REQUEST" && (
                  <Link to="/orders?section=sales" className="btn btn-green" style={{ padding: "4px 10px", fontSize: "0.78rem" }}>
                    Approve / Reject →
                  </Link>
                )}
                {n.notification_type === "EXCHANGE_REQUEST" && (
                  <Link to="/exchange" className="btn btn-navy" style={{ padding: "4px 10px", fontSize: "0.78rem" }}>
                    Review Exchange →
                  </Link>
                )}
                {!n.read_status && (
                  <button className="btn btn-outline" style={{ padding: "4px 10px", fontSize: "0.78rem" }} onClick={() => markRead(n.notification_id)}>
                    Mark Read
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
