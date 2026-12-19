import { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import { apiRequest } from "../services/api";
import Logo from "./Logo";

export default function Navbar() {
  const { student, logout } = useAuth();
  const { count } = useCart();
  const navigate = useNavigate();
  const location = useLocation();
  const [pendingRequests, setPendingRequests] = useState(0);

  useEffect(() => {
    if (!student) return undefined;
    function refreshCount() {
      apiRequest("/api/dashboard/summary")
        .then((res) => setPendingRequests(res?.metrics?.pending_approvals || 0))
        .catch(() => {});
    }
    refreshCount();
    const timer = setInterval(refreshCount, 5000);
    window.addEventListener("focus", refreshCount);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", refreshCount);
    };
  }, [student]);

  if (!student) return null;

  const isAdminContext = student?.role === "admin" || location.pathname.startsWith("/admin");

  const allNavItems = [
    { to: "/dashboard", icon: "🏠", label: "Home" },
    { to: "/profile", icon: "👤", label: "User Profile Management" },
    { to: "/marketplace", icon: "🔍", label: "Browse Products" },
    {
      to: "/trade",
      icon: "🛒",
      label: count > 0 ? `Cart & Seller Upload (${count})` : "Cart & Seller Upload",
    },
    {
      to: "/my-products",
      icon: "📦",
      label: pendingRequests > 0 ? `My Products (${pendingRequests})` : "My Products",
    },
    {
      to: "/buyer-requests",
      icon: "📬",
      label: pendingRequests > 0 ? `Buyer Requests (${pendingRequests})` : "Buyer Requests",
    },
    { to: "/assistant", icon: "🔎", label: "Smart Search" },
    { to: "/reviews", icon: "⭐", label: "Ratings & Reviews" },
    { to: "/admin", icon: "⚙️", label: "Admin Dashboard" },
  ];

  const hiddenInAdmin = new Set(["/dashboard", "/assistant", "/reviews"]);
  const hiddenInUser = new Set(["/admin", "/trade"]);
  const navItems = isAdminContext
    ? allNavItems.filter((item) => !hiddenInAdmin.has(item.to))
    : allNavItems.filter((item) => !hiddenInUser.has(item.to));

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <aside className="sidebar" aria-label="Primary Sidebar Navigation">
      <div>
        <NavLink to={isAdminContext ? "/admin" : "/dashboard"} className="brand sidebar-brand">
          <Logo light size={36} />
          <div>
            <div className="brand-top">AI POWERED</div>
            <div className="brand-sub">CAMPUS COMMERCE</div>
          </div>
        </NavLink>

        <nav className="nav-links">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          {student.profile_picture ? (
            <img
              src={student.profile_picture}
              alt={student.name}
              style={{ width: 34, height: 34, borderRadius: "50%", objectFit: "cover", flexShrink: 0 }}
            />
          ) : (
            <div className="sidebar-avatar">{(student.name?.[0] || "S").toUpperCase()}</div>
          )}
          <div style={{ minWidth: 0 }}>
            <div className="sidebar-user-name">
              {student.name}
            </div>
            <div className="sidebar-user-meta">
              {student.student_id} • {student.role?.toUpperCase()}
            </div>
          </div>
        </div>
        <button type="button" onClick={handleLogout} className="btn sidebar-logout-btn" style={{ width: "100%", padding: "9px 12px", fontSize: "0.85rem" }}>
          🚪 Logout
        </button>
      </div>
    </aside>
  );
}
