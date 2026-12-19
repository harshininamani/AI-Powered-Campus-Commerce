import { useSearchParams } from "react-router-dom";
import CartPage from "./CartPage";
import MyOrdersPage from "./MyOrdersPage";
import MyProductsPage from "./MyProductsPage";
import UploadProductPage from "./UploadProductPage";

const TABS = [
  { key: "cart", label: "🛒 Cart" },
  { key: "sell", label: "📦 Seller Upload" },
  { key: "mylistings", label: "🏷️ My Listings" },
  { key: "orders", label: "📋 My Orders & Return / Exchange" },
];

export default function TradeHubPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = TABS.some((t) => t.key === searchParams.get("tab"))
    ? searchParams.get("tab")
    : "cart";

  return (
    <div>
      <div className="container" style={{ marginBottom: "0", paddingBottom: "0" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px", marginBottom: "10px" }}>
          <h1 style={{ color: "var(--navy)" }}>Cart & Seller Upload</h1>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            {TABS.map((t) => (
              <button
                key={t.key}
                type="button"
                className={`btn ${activeTab === t.key ? "btn-navy" : "btn-outline"}`}
                onClick={() => setSearchParams({ tab: t.key })}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {activeTab === "cart" && <CartPage />}
      {activeTab === "sell" && <UploadProductPage />}
      {activeTab === "mylistings" && <MyProductsPage />}
      {activeTab === "orders" && <MyOrdersPage />}
    </div>
  );
}
