import { Link } from "react-router-dom";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

export default function CoverPage() {
  const { student } = useAuth();

  return (
    <div style={{ minHeight: "100vh", background: "var(--white)", display: "flex", flexDirection: "column" }}>
      {/* Clean Cover Header */}
      <header className="cover-topbar">
        <Link to="/" className="brand">
          <Logo size={38} />
          <div>
            <div className="brand-top">AI POWERED</div>
            <div className="brand-sub">CAMPUS COMMERCE</div>
          </div>
        </Link>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          {student && (
            <Link to="/dashboard" className="btn btn-navy">Go to Dashboard →</Link>
          )}
        </div>
      </header>

      {/* Hero Cover Section */}
      <section className="cover-hero">
        <div
          className="cover-hero-bg"
          style={{ backgroundImage: "url('/assets/campus-hero.jpg')" }}
        />
        <div className="cover-hero-overlay" />

        <div className="cover-hero-content">
          <span className="badge" style={{ background: "#fef3c7", color: "var(--navy)", marginBottom: "14px", fontSize: "0.8rem" }}>
            Exclusive College Student Marketplace
          </span>
          <h1 className="cover-title">
            Find Your<br />
            Next <span>Good Thing</span>
          </h1>
          <p className="cover-subtitle">
            Buy, Sell, Exchange or Rent within your college campus.
          </p>

          <div style={{ display: "flex", gap: "12px", marginTop: "26px", flexWrap: "wrap" }}>
            <Link
              to={student ? "/dashboard" : "/login"}
              className="btn btn-yellow"
              style={{ borderRadius: "999px", padding: "13px 30px", fontSize: "1rem" }}
            >
              Get Started →
            </Link>
          </div>
        </div>

        {/* Navy & Yellow decorative bottom wave */}
        <svg className="cover-wave" viewBox="0 0 1440 90" preserveAspectRatio="none" height="72" aria-hidden="true">
          <path d="M0,45 C420,95 960,5 1440,58 L1440,90 L0,90 Z" fill="#F5B700" />
          <path d="M0,60 C460,100 980,22 1440,72 L1440,90 L0,90 Z" fill="#0B2545" />
        </svg>
      </section>
    </div>
  );
}
