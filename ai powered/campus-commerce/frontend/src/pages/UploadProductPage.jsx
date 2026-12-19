import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";

const CATEGORIES = [
  "Clothing & Fashion",
  "Stationery & Study Supplies",
  "Electronics & Gadgets",
  "Books & Educational Materials",
  "Hostel Essentials",
  "Sports & Fitness",
  "Bags & Accessories",
];

const CONDITIONS = ["Like New", "Very Good", "Good", "Used"];

export default function UploadProductPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const prefill = location.state?.prefill;

  const [form, setForm] = useState({
    product_name: prefill?.product_name || "",
    category: prefill?.category && CATEGORIES.includes(prefill.category) ? prefill.category : "Books & Educational Materials",
    brand: prefill?.brand || "Generic",
    condition: prefill?.condition && CONDITIONS.includes(prefill.condition) ? prefill.condition : "Good",
    usage_level: "Moderate",
    demand_level: "High",
    product_age_months: prefill?.product_age_months ?? 6,
    original_price: prefill?.original_price ?? "",
    expected_price: prefill?.expected_price ?? "",
    listing_type: "Sell",
    description: "",
  });
  const [imageFiles, setImageFiles] = useState(prefill?.imageFile ? [prefill.imageFile] : []);
  const [previewUrls, setPreviewUrls] = useState(prefill?.previewUrl ? [prefill.previewUrl] : []);
  const [prediction, setPrediction] = useState(null);
  const [predicting, setPredicting] = useState(false);
  const [autoDetectedName, setAutoDetectedName] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handlePredict(customForm = form) {
    const origNum = Number(customForm.original_price);
    if (!origNum || origNum <= 0) return;
    setError("");
    setPredicting(true);
    try {
      const res = await apiRequest("/api/ai/predict-price", {
        method: "POST",
        body: JSON.stringify({
          product_name: customForm.product_name || undefined,
          category: customForm.category,
          condition: customForm.condition,
          original_price: origNum,
          product_age_months: Number(customForm.product_age_months) || 6,
          usage_level: customForm.usage_level,
          demand_level: customForm.demand_level,
          brand: customForm.brand || "Generic",
          expected_price: Number(customForm.expected_price) || undefined,
        }),
      });
      setPrediction(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setPredicting(false);
    }
  }

  useEffect(() => {
    const hasImageOrName = imageFiles.length > 0 || form.product_name.trim().length > 0;
    const origNum = Number(form.original_price);
    if (!hasImageOrName || !origNum || origNum <= 0) {
      if (!hasImageOrName) setPrediction(null);
      return undefined;
    }
    const t = setTimeout(() => {
      handlePredict();
    }, 240);
    return () => clearTimeout(t);
  }, [
    form.product_name,
    form.category,
    form.condition,
    form.original_price,
    form.product_age_months,
    form.expected_price,
    imageFiles.length,
  ]);

  async function handleFilesSelect(e) {
    const files = Array.from(e.target.files || []).slice(0, 5);
    if (files.length === 0) return;
    setImageFiles(files);
    setError("");

    const urls = await Promise.all(
      files.map(
        (file) =>
          new Promise((resolve) => {
            const reader = new FileReader();
            reader.onload = (ev) => resolve(ev.target.result);
            reader.readAsDataURL(file);
          })
      )
    );
    setPreviewUrls(urls);

    setPredicting(true);
    try {
      const fd = new FormData();
      fd.append("image", files[0]);
      const userHint = form.product_name.trim() && form.product_name !== autoDetectedName ? form.product_name.trim() : "";
      if (userHint) fd.append("hint", userHint);

      const res = await apiRequest("/api/ai/predict-from-image", {
        method: "POST",
        body: fd,
      });

      if (res.detected) {
        const detected = res.detected;
        const shouldReplaceName = !form.product_name.trim() || form.product_name === autoDetectedName;
        const nextName = shouldReplaceName ? detected.product_name : form.product_name;
        const nextCat = CATEGORIES.includes(detected.category) ? detected.category : form.category;
        const nextCond = CONDITIONS.includes(detected.condition) ? detected.condition : form.condition;
        const nextOrig = form.original_price && !shouldReplaceName ? form.original_price : detected.original_price;
        const nextExpected = res.ai_predicted_price || form.expected_price;

        setAutoDetectedName(detected.product_name);
        setForm((prev) => ({
          ...prev,
          product_name: nextName,
          category: nextCat,
          brand: detected.brand || prev.brand,
          condition: nextCond,
          original_price: nextOrig,
          product_age_months: detected.product_age_months ?? prev.product_age_months,
          expected_price: nextExpected,
        }));
      }
      setPrediction(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setPredicting(false);
    }
  }

  async function handleDescribe() {
    if (!form.product_name.trim()) return;
    try {
      const res = await apiRequest("/api/ai/describe", {
        method: "POST",
        body: JSON.stringify({
          product_name: form.product_name,
          category: form.category,
          condition: form.condition,
          usage_level: form.usage_level,
        }),
      });
      setForm((prev) => ({ ...prev, description: res.description }));
    } catch {}
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fd = new FormData();
      Object.entries(form).forEach(([k, v]) => fd.append(k, v));
      imageFiles.forEach((f) => fd.append("images", f));

      const res = await apiRequest("/api/products/upload", {
        method: "POST",
        body: fd,
      });
      navigate(`/products/${res.product.product_id}`);
    } catch (e2) {
      setError(e2.message);
    } finally {
      setSubmitting(false);
    }
  }

  const orig = Math.round(Number(form.original_price) || 0);
  const sell = Math.round(Number(form.expected_price) || 0);
  const buyerSavings = Math.max(0, orig - sell);

  return (
    <div className="container">
      <h1 style={{ color: "var(--navy)", marginBottom: "16px" }}>Seller Upload — List a Second-Hand Item</h1>
      {error && <div className="alert alert-error">{error}</div>}

      <form onSubmit={handleSubmit}>
        <div className="grid-2" style={{ gridTemplateColumns: "1.45fr 0.75fr" }}>
          <div className="card">
            <div style={{ display: "grid", gridTemplateColumns: "230px 1fr", gap: "20px", alignItems: "start" }}>
              <div>
                <label className="dropzone-box" htmlFor="uploadImgInput">
                  {previewUrls.length > 0 ? (
                    <div style={{ width: "100%" }}>
                      <img src={previewUrls[0]} alt="Preview" style={{ maxWidth: "100%", maxHeight: "145px", borderRadius: "10px", marginBottom: "8px", objectFit: "contain" }} />
                      {previewUrls.length > 1 && (
                        <div style={{ display: "flex", gap: "6px", justifyContent: "center", flexWrap: "wrap", marginBottom: "8px" }}>
                          {previewUrls.slice(1).map((u, idx) => (
                            <img key={idx} src={u} alt={`Extra ${idx + 2}`} style={{ width: "42px", height: "42px", objectFit: "cover", borderRadius: "6px", border: "1px solid var(--border)" }} />
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <>
                      <div style={{ fontSize: "2.2rem", color: "var(--navy)", marginBottom: "6px" }}>☁️</div>
                      <div style={{ fontSize: "0.82rem", color: "var(--muted)", marginBottom: "12px" }}>
                        Upload real photos<br />(up to 5 images)
                      </div>
                    </>
                  )}
                  <span className="btn btn-navy" style={{ padding: "7px 14px", fontSize: "0.82rem" }}>
                    {previewUrls.length > 0 ? `Change Photos (${previewUrls.length})` : "Choose Photos"}
                  </span>
                  <input id="uploadImgInput" type="file" accept="image/*" multiple style={{ display: "none" }} onChange={handleFilesSelect} />
                </label>

                <button type="submit" className="btn btn-yellow" style={{ width: "100%", marginTop: "14px" }} disabled={submitting}>
                  {submitting ? "Listing Item..." : "List Second-Hand Product"}
                </button>
              </div>

              <div>
                <div className="form-group">
                  <label>Product Name</label>
                  <input
                    className="form-control"
                    value={form.product_name}
                    onChange={(e) => setForm({ ...form, product_name: e.target.value })}
                    placeholder="e.g. Casio Scientific Calculator"
                    required
                  />
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
                  <div className="form-group">
                    <label>Category</label>
                    <select className="form-control" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                      {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                  <div className="form-group">
                    <label>Condition (Resale Tier)</label>
                    <select className="form-control" value={form.condition} onChange={(e) => setForm({ ...form, condition: e.target.value })}>
                      {CONDITIONS.map((c) => <option key={c}>{c}</option>)}
                    </select>
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "10px" }}>
                  <div className="form-group">
                    <label>Original Price (₹)</label>
                    <input
                      type="number"
                      className="form-control"
                      value={form.original_price}
                      onChange={(e) => setForm({ ...form, original_price: e.target.value })}
                      placeholder="e.g. 900"
                      min="1"
                      required
                    />
                  </div>
                  <div className="form-group">
                    <label>Brand</label>
                    <input className="form-control" value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} required />
                  </div>
                  <div className="form-group">
                    <label>Age (Months)</label>
                    <input type="number" className="form-control" value={form.product_age_months} onChange={(e) => setForm({ ...form, product_age_months: e.target.value })} min="0" required />
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
                  <div className="form-group">
                    <label>Second-Hand Selling Price (₹)</label>
                    <input
                      type="number"
                      className="form-control"
                      value={form.expected_price}
                      onChange={(e) => setForm({ ...form, expected_price: e.target.value })}
                      placeholder="Auto-filled or custom ₹"
                      min="1"
                      required
                    />
                  </div>
                  <div className="form-group">
                    <label>Listing Type</label>
                    <select className="form-control" value={form.listing_type} onChange={(e) => setForm({ ...form, listing_type: e.target.value })}>
                      <option value="Sell">Sell</option>
                      <option value="Exchange">Exchange</option>
                      <option value="Rent">Rent</option>
                    </select>
                  </div>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label>
                    Condition Description
                    <button type="button" onClick={handleDescribe} style={{ marginLeft: "10px", background: "none", border: "none", color: "var(--blue)", cursor: "pointer", fontWeight: 700 }}>
                      ✨ Auto-Generate
                    </button>
                  </label>
                  <textarea rows={2} className="form-control" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Describe wear, included accessories, and honest condition..." />
                </div>
              </div>
            </div>
          </div>

          {/* Right AI Suggested Second-Hand Price Card */}
          <div className="card" style={{ background: "linear-gradient(180deg, #eff6ff 0%, #ffffff 100%)", borderColor: "#93c5fd" }}>
            <div style={{ fontWeight: 800, color: "var(--navy)", marginBottom: "8px", fontSize: "1.06rem", textAlign: "center" }}>
              ★ AI Second-Hand Price Guide
            </div>

            {predicting ? (
              <div style={{ textAlign: "center", padding: "24px 10px", color: "var(--blue)", fontWeight: 700 }}>
                Analyzing item & predicting price...
              </div>
            ) : !prediction ? (
              <div style={{ textAlign: "center", padding: "22px 10px" }}>
                <div style={{ fontSize: "1.8rem", marginBottom: "8px" }}>📸</div>
                <div style={{ fontWeight: 700, color: "var(--navy)", marginBottom: "6px" }}>
                  Ready to Predict Price
                </div>
                <p style={{ fontSize: "0.84rem", color: "var(--muted)", lineHeight: 1.5 }}>
                  Upload a product photo or enter the product name and Original Price (₹) to automatically predict the AI suggested resale price.
                </p>
              </div>
            ) : (
              <>
                <div style={{ fontSize: "2.35rem", fontWeight: 800, color: "var(--navy)", textAlign: "center" }}>
                  ₹{prediction.ai_predicted_price}
                </div>
                {prediction.condition_baseline_pct && (
                  <div style={{ textAlign: "center", fontSize: "0.78rem", color: "var(--blue)", fontWeight: 700, marginBottom: "10px" }}>
                    {form.condition} Baseline: {prediction.condition_baseline_pct} of ₹{orig} Original Price
                  </div>
                )}

                <div style={{ background: "#fff", border: "1px solid var(--border)", borderRadius: "10px", padding: "10px", fontSize: "0.82rem", display: "grid", gap: "4px", marginBottom: "10px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span>Original Price:</span><strong>₹{orig}</strong>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span>Your Expected Price:</span><strong>₹{sell}</strong>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", color: "#15803d" }}>
                    <span>Estimated Buyer Savings:</span><strong>₹{buyerSavings}</strong>
                  </div>
                  {prediction.estimated_price_range && (
                    <div style={{ display: "flex", justifyContent: "space-between", color: "var(--blue)" }}>
                      <span>AI Range:</span><strong>₹{prediction.estimated_price_range.min}–₹{prediction.estimated_price_range.max}</strong>
                    </div>
                  )}
                </div>

                {prediction.explanation && (
                  <p style={{ fontSize: "0.78rem", color: "var(--muted)", marginBottom: "12px" }}>
                    {prediction.explanation}
                  </p>
                )}

                <button
                  type="button"
                  className="btn btn-navy"
                  style={{ width: "100%" }}
                  onClick={() => setForm({ ...form, expected_price: prediction.ai_predicted_price })}
                >
                  Accept Suggested Price (₹{prediction.ai_predicted_price})
                </button>
              </>
            )}
          </div>
        </div>
      </form>
    </div>
  );
}
