import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../services/api";

const ALL_INTERESTS = [
  "Books", "Electronics", "Stationery", "Furniture", "Clothing",
  "Sports Equipment", "Hostel Essentials", "Others",
];

export default function ProfilePage() {
  const { student, setStudent } = useAuth();
  const [form, setForm] = useState({
    name: student?.name || "",
    phone: student?.phone || "",
    department: student?.department || "",
    year: student?.year || "3rd Year",
    interests: student?.interests || [],
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [uploadingPic, setUploadingPic] = useState(false);

  function toggleInterest(cat) {
    setForm((prev) => ({
      ...prev,
      interests: prev.interests.includes(cat)
        ? prev.interests.filter((c) => c !== cat)
        : [...prev.interests, cat],
    }));
  }

  async function handleSave(e) {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const res = await apiRequest("/api/auth/profile", {
        method: "PUT",
        body: JSON.stringify(form),
      });
      setStudent(res.student);
      setMsg(res.message);
    } catch (e2) {
      setErr(e2.message);
    }
  }

  async function handlePictureUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingPic(true);
    setMsg("");
    setErr("");
    try {
      const fd = new FormData();
      fd.append("image", file);
      const res = await apiRequest("/api/auth/profile-picture", {
        method: "POST",
        body: fd,
      });
      setStudent(res.student);
      setMsg(res.message);
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setUploadingPic(false);
    }
  }

  return (
    <div className="container" style={{ maxWidth: "760px" }}>
      <div className="card">
        <div style={{ display: "flex", alignItems: "center", gap: "18px", marginBottom: "20px", paddingBottom: "18px", borderBottom: "1px solid var(--border)", flexWrap: "wrap" }}>
          {student?.profile_picture ? (
            <img
              src={student.profile_picture}
              alt={student.name}
              style={{ width: 78, height: 78, borderRadius: "50%", objectFit: "cover", border: "3px solid var(--yellow)" }}
            />
          ) : (
            <div style={{ width: 78, height: 78, borderRadius: "50%", background: "var(--navy)", color: "var(--yellow)", fontSize: "1.9rem", fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center" }}>
              {(student?.name?.[0] || "S").toUpperCase()}
            </div>
          )}

          <div>
            <h1 style={{ color: "var(--navy)", fontSize: "1.45rem" }}>{student?.name}</h1>
            <p style={{ color: "var(--muted)", fontSize: "0.88rem", marginBottom: "8px" }}>
              {student?.student_id} • {student?.email} • Role: <strong>{student?.role?.toUpperCase()}</strong>
            </p>
            <label className="btn btn-yellow" style={{ padding: "6px 14px", fontSize: "0.82rem", cursor: "pointer" }}>
              {uploadingPic ? "Uploading..." : "📷 Upload Profile Picture"}
              <input type="file" accept="image/*" style={{ display: "none" }} onChange={handlePictureUpload} />
            </label>
          </div>
        </div>

        {msg && <div className="alert alert-success">{msg}</div>}
        {err && <div className="alert alert-error">{err}</div>}

        <form onSubmit={handleSave}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
            <div className="form-group">
              <label>Full Name</label>
              <input className="form-control" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Mobile Number</label>
              <input className="form-control" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Department</label>
              <input className="form-control" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} required />
            </div>
            <div className="form-group">
              <label>Year of Study</label>
              <select className="form-control" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })}>
                <option>1st Year</option><option>2nd Year</option><option>3rd Year</option><option>4th Year</option>
              </select>
            </div>
          </div>

          <div className="form-group">
            <label>Preferences & Interests (Powers AI Recommendations & Smart Email Alerts)</label>
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginTop: "6px" }}>
              {ALL_INTERESTS.map((cat) => (
                <label key={cat} style={{ display: "flex", alignItems: "center", gap: "6px", padding: "6px 12px", borderRadius: "999px", border: "1px solid var(--border)", background: "#f8fafc", fontSize: "0.84rem", cursor: "pointer" }}>
                  <input type="checkbox" checked={form.interests.includes(cat)} onChange={() => toggleInterest(cat)} />
                  {cat}
                </label>
              ))}
            </div>
          </div>

          <button type="submit" className="btn btn-navy">Save Profile & Preferences</button>
        </form>
      </div>
    </div>
  );
}
