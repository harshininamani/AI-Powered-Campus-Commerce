import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import Navbar from "./components/Navbar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { CartProvider } from "./context/CartContext";
import AdminDashboardPage from "./pages/AdminDashboardPage";
import BuyerRequestsPage from "./pages/BuyerRequestsPage";
import CoverPage from "./pages/CoverPage";
import DashboardPage from "./pages/DashboardPage";
import ExchangeProductsPage from "./pages/ExchangeProductsPage";
import LoginPage from "./pages/LoginPage";
import MarketplacePage from "./pages/MarketplacePage";
import MyOrdersPage from "./pages/MyOrdersPage";
import MyProductsPage from "./pages/MyProductsPage";
import ProductDetailsPage from "./pages/ProductDetailsPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import ReviewsComplaintsPage from "./pages/ReviewsComplaintsPage";
import SellerApprovalPage from "./pages/SellerApprovalPage";
import TradeHubPage from "./pages/TradeHubPage";
import TrustAssistantPage from "./pages/TrustAssistantPage";
import UploadProductPage from "./pages/UploadProductPage";
import VerifyAccountPage from "./pages/VerifyAccountPage";

function ProtectedRoute({ children }) {
  const { student, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="container">Loading session...</div>;
  if (!student) {
    const redirect = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?redirect=${redirect}`} replace />;
  }
  return children;
}

function AppShell() {
  const { student } = useAuth();
  const location = useLocation();
  const showSidebar = Boolean(student) && location.pathname !== "/";

  return (
    <div className={showSidebar ? "app-shell" : ""}>
      {showSidebar && <Navbar />}
      <main className={showSidebar ? "main-content" : ""}>
        <Routes>
          <Route path="/" element={<CoverPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/verify" element={<ProtectedRoute><VerifyAccountPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
          <Route path="/marketplace" element={<ProtectedRoute><MarketplacePage /></ProtectedRoute>} />
          <Route path="/trade" element={<ProtectedRoute><TradeHubPage /></ProtectedRoute>} />
          <Route path="/buyer-requests" element={<ProtectedRoute><BuyerRequestsPage /></ProtectedRoute>} />
          <Route path="/cart" element={<Navigate to="/trade?tab=cart" replace />} />
          <Route path="/products/:productId" element={<ProtectedRoute><ProductDetailsPage /></ProtectedRoute>} />
          <Route path="/sell" element={<ProtectedRoute><UploadProductPage /></ProtectedRoute>} />
          <Route path="/exchange" element={<ProtectedRoute><ExchangeProductsPage /></ProtectedRoute>} />
          <Route path="/my-products" element={<ProtectedRoute><MyProductsPage /></ProtectedRoute>} />
          <Route path="/orders" element={<ProtectedRoute><MyOrdersPage /></ProtectedRoute>} />
          <Route path="/seller-approval" element={<ProtectedRoute><SellerApprovalPage /></ProtectedRoute>} />
          <Route path="/ai-predict" element={<Navigate to="/marketplace" replace />} />
          <Route path="/assistant" element={<ProtectedRoute><TrustAssistantPage /></ProtectedRoute>} />
          <Route path="/reviews" element={<ProtectedRoute><ReviewsComplaintsPage /></ProtectedRoute>} />
          <Route path="/notifications" element={<Navigate to="/orders" replace />} />
          <Route path="/admin" element={<ProtectedRoute><AdminDashboardPage /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <BrowserRouter>
          <AppShell />
        </BrowserRouter>
      </CartProvider>
    </AuthProvider>
  );
}
