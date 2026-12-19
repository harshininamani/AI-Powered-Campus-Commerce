import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

export default function ResetPasswordPage() {
  const { completeTokenSession } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [step, setStep] = useState(1);
  const [deliveryInfo, setDeliveryInfo] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function requestOtp(e) {
    if (e) e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest("/api/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: email.trim().toLowerCase() }),
      });
      setDeliveryInfo(res);
      setOtp("");
      setStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleResetSubmit(e) {
    e.preventDefault();
    setError("");
    if (newPassword !== confirmPassword) {
      setError("New password and confirm password do not match.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest("/api/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim().toLowerCase(),
          otp: otp.trim(),
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      completeTokenSession(res.access_token, res.student);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <div className="auth-brand-row">
          <Logo size={40} />
          <div className="auth-brand-title">
            AI POWERED
            <span>CAMPUS COMMERCE SYSTEM</span>
          </div>
        </div>

        <Link to="/login" style={{ display: "inline-block", color: "var(--blue)", fontSize: "0.88rem", fontWeight: 700, marginBottom: "14px" }}>
          ← Back to Sign In
        </Link>

        <h1 style={{ fontSize: "1.65rem", fontWeight: 800, color: "var(--navy)", marginBottom: "6px" }}>
          Forgot Password — Phone & Email OTP
        </h1>
        <p style={{ color: "var(--muted)", fontSize: "0.9rem", marginBottom: "18px" }}>
          Enter your registered email to receive a 6-digit OTP on your registered phone and email.
        </p>

        {error && <div className="alert alert-error">{error}</div>}

        {step === 1 ? (
          <form onSubmit={requestOtp}>
            <div className="form-group">
              <label>Registered Account Email</label>
              <div className="input-with-icon">
                <span className="field-icon">✉️</span>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Enter your registered email"
                  required
                />
              </div>
            </div>

            <button type="submit" className="btn btn-navy auth-pill-btn" style={{ marginTop: "8px" }} disabled={loading}>
              {loading ? "Sending 6-Digit OTP..." : "Send OTP to Phone & Email"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleResetSubmit}>
            {deliveryInfo && (
              <div className="alert alert-success" style={{ fontSize: "0.85rem" }}>
                <div>✓ {deliveryInfo.message}</div>
                <div style={{ marginTop: "4px", fontWeight: 600 }}>
                  📱 Phone ({deliveryInfo.masked_phone}): {deliveryInfo.sms_delivery === "SENT_SMS_TWILIO" || deliveryInfo.sms_delivery === "SENT_SMS_FAST2SMS" ? "SMS Sent" : "Local Simulation Mode"}
                  {" • "}
                  ✉️ Email: {deliveryInfo.email_delivery === "SENT_SMTP" ? "Sent via Gmail" : "Local Simulation Mode"}
                </div>
                {deliveryInfo.demo_otp && (
                  <div style={{ marginTop: "6px", padding: "6px 10px", background: "#ffffff", borderRadius: "8px", border: "1px solid #86efac", color: "#0b2545" }}>
                    <strong>Local Demo OTP:</strong> <code style={{ fontSize: "1rem", fontWeight: 800 }}>{deliveryInfo.demo_otp}</code>
                    <div style={{ fontSize: "0.74rem", color: "#475569", marginTop: "2px" }}>
                      To receive this OTP on your physical phone/inbox, configure Gmail SMTP or Twilio/Fast2SMS in <code>campus-commerce/.env</code>.
                    </div>
                  </div>
                )}
              </div>
            )}

            <div className="form-group">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <label>6-Digit OTP</label>
                <button
                  type="button"
                  onClick={() => requestOtp()}
                  disabled={loading}
                  style={{ background: "none", border: "none", color: "var(--blue)", fontWeight: 700, fontSize: "0.82rem", cursor: "pointer" }}
                >
                  Resend OTP
                </button>
              </div>
              <div className="input-with-icon">
                <span className="field-icon">📲</span>
                <input
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  placeholder="Enter 6-digit OTP"
                  maxLength={6}
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label>New Password</label>
              <div className="input-with-icon">
                <span className="field-icon">🔒</span>
                <input
                  type="password"
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label>Confirm New Password</label>
              <div className="input-with-icon">
                <span className="field-icon">🔒</span>
                <input
                  type="password"
                  minLength={6}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter new password"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn auth-pill-btn"
              style={{ marginTop: "8px", background: "var(--yellow)", color: "var(--navy)" }}
              disabled={loading}
            >
              {loading ? "Verifying OTP..." : "Verify OTP & Update Password"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
