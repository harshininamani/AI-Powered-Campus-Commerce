import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

export default function VerifyAccountPage() {
  const { student, setStudent } = useAuth();
  const location = useLocation();
  const initialCode = new URLSearchParams(location.search).get("code") || "";

  const [code, setCode] = useState(initialCode);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [demoCodeHint, setDemoCodeHint] = useState(initialCode);

  async function handleVerify(e) {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const res = await apiRequest("/api/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
      setStudent(res.student);
      setMsg(res.message);
    } catch (e2) {
      setErr(e2.message);
    }
  }

  async function handleResend() {
    setMsg("");
    setErr("");
    try {
      const res = await apiRequest("/api/auth/resend-verification", { method: "POST" });
      setDemoCodeHint(res.verification_code);
      setMsg(`${res.message} (Code: ${res.verification_code})`);
    } catch (e2) {
      setErr(e2.message);
    }
  }

  return (
    <div className="container" style={{ maxWidth: "620px" }}>
      <div className="card">
        <h1 style={{ color: "var(--navy)", marginBottom: "6px" }}>
          🔐 College ID & Official Email Verification
        </h1>
        <p style={{ color: "var(--muted)", marginBottom: "18px", fontSize: "0.9rem" }}>
          Confirms that your College ID (<strong>{student?.student_id}</strong>) and email (<strong>{student?.email}</strong>) belong to our campus.
        </p>

        {msg && <div className="alert alert-success">{msg}</div>}
        {err && <div className="alert alert-error">{err}</div>}

        {student?.is_verified ? (
          <div className="alert alert-success">
            ✅ Your College ID (<strong>{student.student_id}</strong>) and official email are <strong>VERIFIED</strong> ({student.role?.toUpperCase()}).
          </div>
        ) : (
          <div>
            {demoCodeHint && (
              <div className="alert alert-info">
                Prototype Verification Code: <strong>{demoCodeHint}</strong>
              </div>
            )}
            <form onSubmit={handleVerify}>
              <div className="form-group">
                <label>Enter 6-Digit Verification Code</label>
                <input
                  className="form-control"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="6-digit code"
                  required
                />
              </div>
              <div style={{ display: "flex", gap: "10px" }}>
                <button type="submit" className="btn btn-navy">Verify Account</button>
                <button type="button" className="btn btn-outline" onClick={handleResend}>Resend Code</button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
