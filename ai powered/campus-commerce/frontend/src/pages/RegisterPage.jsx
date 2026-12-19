import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    student_id: "",
    name: "",
    email: "",
    phone: "",
    department: "CSE",
    year: "3rd Year",
    role: "student",
    password: "",
  });
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (form.password !== confirmPassword) {
      setError("Password and Confirm Password do not match.");
      return;
    }
    const emailClean = form.email.trim().toLowerCase();
    const emailOk = /^[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9])?@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,10}$/.test(emailClean);
    if (!emailOk || emailClean.includes("..") || emailClean.split("@")[0].includes("+")) {
      setError("Enter a valid primary email ID (no '+', '..', or invalid format).");
      return;
    }
    setLoading(true);
    try {
      const data = await register({ ...form, email: emailClean });
      if (form.role === "admin" || data?.student?.role === "admin") {
        navigate("/admin");
      } else {
        const code = data?.verification_code || "";
        navigate(`/verify${code ? `?code=${encodeURIComponent(code)}` : ""}`);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-split" style={{ maxWidth: "980px" }}>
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
              height: "235px",
              objectFit: "cover",
              WebkitMaskImage: "linear-gradient(to bottom, transparent 0%, black 38%)",
              maskImage: "linear-gradient(to bottom, transparent 0%, black 38%)",
            }}
          />
        </div>

        <div style={{ padding: "26px 34px" }}>
          <h1 style={{ textAlign: "center", fontSize: "1.35rem", fontWeight: 800, color: "var(--navy)", marginBottom: "12px" }}>
            {form.role === "admin" ? "Admin Registration" : "User Registration"}
          </h1>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: "8px",
              marginBottom: "12px",
              padding: "4px",
              background: "#f1f5fb",
              borderRadius: "12px",
              border: "1px solid var(--border)",
            }}
            role="group"
            aria-label="Select Registration Role"
          >
            <button
              type="button"
              className={`btn ${form.role === "student" ? "btn-navy" : ""}`}
              style={{
                padding: "7px 12px",
                fontSize: "0.85rem",
                background: form.role === "student" ? undefined : "transparent",
                color: form.role === "student" ? undefined : "var(--text-secondary)",
                boxShadow: form.role === "student" ? undefined : "none",
              }}
              onClick={() => setForm({ ...form, role: "student" })}
            >
              👤 User
            </button>
            <button
              type="button"
              className={`btn ${form.role === "admin" ? "btn-navy" : ""}`}
              style={{
                padding: "7px 12px",
                fontSize: "0.85rem",
                background: form.role === "admin" ? undefined : "transparent",
                color: form.role === "admin" ? undefined : "var(--text-secondary)",
                boxShadow: form.role === "admin" ? undefined : "none",
              }}
              onClick={() => setForm({ ...form, role: "admin" })}
            >
              🛡️ Admin
            </button>
          </div>

          {error && <div className="alert alert-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group" style={{ marginBottom: "10px" }}>
              <div className="input-with-icon">
                <span className="field-icon">👤</span>
                <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Full Name" required />
              </div>
            </div>

            <div className="form-group" style={{ marginBottom: "10px" }}>
              <div className="input-with-icon">
                <span className="field-icon">✉️</span>
                <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="College Email ID" required />
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px", marginBottom: "10px" }}>
              <div className="input-with-icon">
                <span className="field-icon">🪪</span>
                <input value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} placeholder="College ID" required />
              </div>
              <div className="input-with-icon">
                <span className="field-icon">📱</span>
                <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="Mobile Number" required />
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px", marginBottom: "10px" }}>
              <input className="form-control" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} placeholder="Dept" required />
              <select className="form-control" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })}>
                <option>1st Year</option><option>2nd Year</option><option>3rd Year</option><option>4th Year</option>
              </select>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px", marginBottom: "12px" }}>
              <div className="input-with-icon">
                <span className="field-icon">🔒</span>
                <input type="password" minLength={6} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Create Password" required />
              </div>
              <div className="input-with-icon">
                <span className="field-icon">🔒</span>
                <input type="password" minLength={6} value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Confirm Password" required />
              </div>
            </div>

            <button type="submit" className="btn btn-navy" style={{ width: "100%" }} disabled={loading}>
              {loading ? "Registering..." : "Register"}
            </button>
          </form>

          <p style={{ marginTop: "10px", fontSize: "0.86rem", textAlign: "center", color: "var(--muted)" }}>
            Already have an account? <Link to="/login" style={{ color: "var(--blue)", fontWeight: 700 }}>Login</Link>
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
