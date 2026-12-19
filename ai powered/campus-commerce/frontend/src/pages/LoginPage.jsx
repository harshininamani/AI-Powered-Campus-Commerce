import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [studentId, setStudentId] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("student");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const redirectTo = new URLSearchParams(location.search).get("redirect") || "/dashboard";

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const signedUser = await login(studentId, password, role);
      if (role === "admin" || signedUser?.role === "admin") {
        navigate("/admin");
      } else {
        navigate(redirectTo);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-split">
        <div className="auth-left">
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "10px", marginTop: "12px" }}>
            <Logo light size={62} />
            <h2 style={{ fontSize: "1.45rem", fontWeight: 800, letterSpacing: "0.4px" }}>
              AI POWERED
              <span style={{ display: "block", color: "var(--yellow)" }}>CAMPUS COMMERCE</span>
            </h2>
            <p style={{ color: "#cbd5e1", fontSize: "0.9rem" }}>
              Buy • Sell • Exchange • Rent<br />Within Your Campus
            </p>
          </div>
          <img
            src="/assets/campus-hero.jpg"
            alt="College Campus"
            style={{
              width: "calc(100% + 52px)",
              margin: "24px -26px 0",
              height: "215px",
              objectFit: "cover",
              WebkitMaskImage: "linear-gradient(to bottom, transparent 0%, black 38%)",
              maskImage: "linear-gradient(to bottom, transparent 0%, black 38%)",
            }}
          />
        </div>

        <div style={{ padding: "30px 36px" }}>
          <h1 style={{ textAlign: "center", fontSize: "1.35rem", fontWeight: 800, color: "var(--navy)", marginBottom: "14px" }}>
            {role === "admin" ? "Admin Login" : "User Login"}
          </h1>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: "8px",
              marginBottom: "16px",
              padding: "4px",
              background: "#f1f5fb",
              borderRadius: "12px",
              border: "1px solid var(--border)",
            }}
            role="group"
            aria-label="Select Role"
          >
            <button
              type="button"
              className={`btn ${role === "student" ? "btn-navy" : ""}`}
              style={{
                padding: "8px 12px",
                fontSize: "0.86rem",
                background: role === "student" ? undefined : "transparent",
                color: role === "student" ? undefined : "var(--text-secondary)",
                boxShadow: role === "student" ? undefined : "none",
              }}
              onClick={() => setRole("student")}
            >
              👤 User
            </button>
            <button
              type="button"
              className={`btn ${role === "admin" ? "btn-navy" : ""}`}
              style={{
                padding: "8px 12px",
                fontSize: "0.86rem",
                background: role === "admin" ? undefined : "transparent",
                color: role === "admin" ? undefined : "var(--text-secondary)",
                boxShadow: role === "admin" ? undefined : "none",
              }}
              onClick={() => setRole("admin")}
            >
              🛡️ Admin
            </button>
          </div>

          {error && <div className="alert alert-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <div className="input-with-icon">
                <span className="field-icon">✉️</span>
                <input
                  value={studentId}
                  onChange={(e) => setStudentId(e.target.value)}
                  placeholder="College Email ID or Student ID"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <div className="input-with-icon">
                <span className="field-icon">🔒</span>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Password"
                  required
                />
              </div>
            </div>

            <button type="submit" className="btn btn-navy" style={{ width: "100%", marginTop: "6px" }} disabled={loading}>
              {loading ? "Signing In..." : "Login"}
            </button>
          </form>

          <div style={{ textAlign: "center", marginTop: "12px", fontSize: "0.86rem" }}>
            <Link to="/reset-password" style={{ color: "var(--blue)", fontWeight: 700 }}>
              Forgot Password?
            </Link>
          </div>

          <p style={{ marginTop: "10px", fontSize: "0.86rem", textAlign: "center", color: "var(--muted)" }}>
            New here?{" "}
            <Link to="/register" style={{ color: "var(--blue)", fontWeight: 700 }}>
              Register
            </Link>
          </p>

          <div className="auth-divider">OR</div>
          <Link to="/verify" className="btn btn-outline" style={{ width: "100%" }}>
            ✉️ Verify with College Email
          </Link>
        </div>
      </div>
    </div>
  );
}
