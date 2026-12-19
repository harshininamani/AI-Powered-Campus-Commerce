import { createPortal } from "react-dom";

export default function ExchangeTermsModal({ open, productName, onClose, onAccept }) {
  if (!open) return null;

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="exchange-terms-title"
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(8, 28, 54, 0.62)",
        backdropFilter: "blur(4px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "20px",
        zIndex: 9999,
      }}
    >
      <div
        className="card"
        onClick={(e) => e.stopPropagation()}
        style={{
          width: "100%",
          maxWidth: "560px",
          padding: "26px 28px",
          borderRadius: "22px",
          boxShadow: "0 24px 56px rgba(8, 28, 54, 0.28)",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "12px", marginBottom: "12px" }}>
          <div>
            <span className="badge badge-navy" style={{ marginBottom: "6px" }}>
              🔄 Product Exchange
            </span>
            <h2 id="exchange-terms-title" style={{ color: "var(--navy)", fontSize: "1.28rem", fontWeight: 800 }}>
              Exchange – Terms &amp; Conditions
            </h2>
            {productName && (
              <div style={{ fontSize: "0.84rem", color: "var(--muted)", marginTop: "2px" }}>
                Item: <strong>{productName}</strong>
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            style={{
              background: "#f1f5fb",
              border: "1px solid var(--border)",
              borderRadius: "10px",
              width: "34px",
              height: "34px",
              cursor: "pointer",
              fontWeight: 800,
              color: "var(--navy)",
            }}
          >
            ✕
          </button>
        </div>

        <ol
          style={{
            paddingLeft: "20px",
            display: "grid",
            gap: "10px",
            fontSize: "0.91rem",
            color: "var(--text-secondary)",
            lineHeight: 1.55,
            marginBottom: "16px",
          }}
        >
          <li>Only registered and verified college students can rent or exchange products.</li>
          <li>Both students must provide accurate product details and disclose any damages or defects.</li>
          <li>Both parties must agree on the rental price, duration, return date or exchange conditions before confirmation.</li>
          <li>Students must handle products carefully, complete the agreed transaction and report any disputes to the administrator.</li>
        </ol>

        <div
          style={{
            padding: "12px 14px",
            borderRadius: "12px",
            background: "#eff6ff",
            border: "1px solid #bfdbfe",
            color: "var(--navy)",
            fontSize: "0.87rem",
            fontWeight: 600,
            marginBottom: "18px",
          }}
        >
          <strong>Agreement:</strong> By clicking Accept &amp; Continue, you agree to all the above terms and conditions.
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-outline" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn-yellow" onClick={onAccept}>
            Accept &amp; Continue →
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
}
