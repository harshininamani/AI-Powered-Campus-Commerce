# AI-Powered Campus Commerce Platform

Full-stack college marketplace built with **React.js (Vite)**, **Python FastAPI**, **MongoDB**, **Machine Learning Price Prediction (Random Forest Ensemble)**, **JWT Authentication**, and **Gmail SMTP**.

## 1. Project Folder Structure

```text
campus-commerce/
├── backend/
│   ├── app/
│   │   ├── ai/               # Personalized recommendations, Trust Analytics, Smart Assistant
│   │   ├── authentication/   # Email normalization/validation & JWT + RBAC security
│   │   ├── database/         # MongoDB connection, indexes & synthetic seed data
│   │   ├── email/            # Gmail SMTP & SMS notification logger
│   │   ├── models/           # Database collection re-exports
│   │   ├── routes/           # Auth, Products, Orders, Exchanges, Reviews, Notifications, Admin
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Domain service re-exports
│   │   └── config.py         # Environment settings loader
│   ├── uploads/              # Uploaded product & profile images (/uploads static mount)
│   └── main.py               # FastAPI application entrypoint
├── dataset/
│   └── campus_products.csv   # 600 synthetic campus product records
├── frontend/
│   ├── public/assets/        # Campus hero & product sample images
│   ├── src/
│   │   ├── components/       # Logo, left-sidebar Navbar
│   │   ├── context/          # AuthContext (JWT session state)
│   │   ├── pages/            # Cover, Login, Register, ResetPassword, Profile, Marketplace, Details, Upload, Exchange, Orders, Approval, AI Price, Trust & Assistant, Reviews, Notifications, Admin
│   │   ├── services/         # Fetch API client with Bearer token injection
│   │   └── styles/           # Responsive navy/white/gold UI theme
│   └── vite.config.js        # Dev proxy (/api & /uploads -> http://127.0.0.1:8001)
├── ml_models/
│   ├── saved_model/          # Trained price_model.joblib & model_metrics.json
│   ├── generate_dataset.py   # Generates 600 synthetic records in dataset/campus_products.csv
│   ├── pure_rf.py            # Pure-Python RandomForestRegressor fallback pipeline
│   ├── price_prediction.py   # Inference helper (predicted price, range, comparison)
│   └── train_model.py        # Cleans CSV, trains model, evaluates MAE & R²
├── tests/                    # Automated pytest end-to-end & unit suites
├── .env.example              # Environment configuration template
└── requirements.txt          # Python dependencies
```

## 2. Environment Configuration

1. Ensure MongoDB Community Server is running locally on `127.0.0.1:27017`.
2. Copy `.env.example` to `.env` inside `campus-commerce/`:
   - `MONGO_URI=mongodb://127.0.0.1:27017/`
   - `MONGO_DB_NAME=campus_commerce_v2`
   - `JWT_SECRET_KEY=<your-secret>`
   - `FRONTEND_BASE_URL=http://127.0.0.1:5173`
   - `BACKEND_BASE_URL=http://127.0.0.1:8001`
3. For live Gmail notifications & email OTPs, configure `SMTP_EMAIL` and `SMTP_APP_PASSWORD` (Google Account -> Security -> 2-Step Verification -> App Passwords). When omitted (such as during automated tests), emails are safely recorded in MongoDB `email_logs` with `SIMULATED_NO_SMTP_CREDENTIALS`.
4. Optional Phone SMS OTP (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` or `FAST2SMS_API_KEY`) and External AI descriptions (`EXTERNAL_AI_API_KEY`, `EXTERNAL_AI_API_URL`) remain server-side only and are never exposed to frontend code.

## 3. Dataset & AI Price Prediction Model

```powershell
cd campus-commerce
python ml_models/generate_dataset.py
python ml_models/train_model.py
```

- Dataset: `dataset/campus_products.csv` (**600 synthetic records** across Books, Electronics, Calculators, Laptops, Mobile Phones, Furniture, Clothing, Sports Equipment, Hostel Essentials).
- Saved metrics (`ml_models/saved_model/model_metrics.json`): **MAE = 865.04**, **R² = 0.9569** (`480` train / `120` test split).

## 4. Installation & Running the Platform

### Install Dependencies
```powershell
pip install -r requirements.txt
cd frontend
npm install
```

### Run Backend (FastAPI on `127.0.0.1:8001`)
Swagger UI is available at `http://127.0.0.1:8001/docs`.
```powershell
cd backend
uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

### Run Frontend (React Vite on `127.0.0.1:5173`)
```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

## 5. Synthetic Demo Accounts (Testing)

| Role | Name | ID | Email | Password |
| :--- | :--- | :--- | :--- | :--- |
| Student | Rahul Sharma | `KITS101` | `rahul.kits101@campus.edu` | `Rahul@123` |
| Student | Priya Nair | `KITS102` | `priya.kits102@campus.edu` | `Priya@123` |
| Student | Karthik Reddy | `KITS103` | `karthik.kits103@campus.edu` | `Karthik@123` |
| Student | Ananya Verma | `KITS104` | `ananya.kits104@campus.edu` | `Ananya@123` |
| Admin / Staff | Campus Admin | `ADMIN001` | `admin@campus.edu` | `Admin@123` |

## 6. Key API Endpoints

- **Auth & Profile**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/staff-login` (blocks students with `403`), `POST /api/auth/verify-email`, `POST /api/auth/resend-verification`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`, `GET /api/auth/me`, `PUT /api/auth/profile`, `POST /api/auth/profile-picture`, `POST /api/auth/logout`
- **Products**: `GET /api/products`, `GET /api/products/my`, `GET /api/products/{product_id}`, `POST /api/products/upload`
- **Orders & Secure Seller Approval**: `POST /api/orders`, `GET /api/orders/my-purchases`, `GET /api/orders/my-sales`, `GET /api/orders/{order_id}`, `GET /api/orders/token-info`, `POST /api/orders/respond-token`, `POST /api/orders/{order_id}/respond`
- **Exchanges**: `POST /api/exchanges`, `GET /api/exchanges/my`, `GET /api/exchanges/token-info`, `POST /api/exchanges/respond-token`, `POST /api/exchanges/{exchange_id}/respond`
- **AI & Trust**: `POST /api/ai/predict-price`, `POST /api/ai/describe`, `GET /api/ai/recommendations`, `GET /api/ai/trust-analytics`, `POST /api/ai/chat`
- **Notifications, Reviews & Complaints**: `GET /api/notifications`, `POST /api/notifications/{notification_id}/read`, `GET /api/emails/logs`, `GET /api/dashboard/summary`, `GET|POST /api/reviews`, `GET|POST /api/complaints`
- **Admin / Staff**: `GET /api/admin/overview`, `POST /api/admin/users/{student_id}/toggle-active`, `POST /api/admin/users/{student_id}/verify`, `POST /api/admin/users/{student_id}/toggle-role`, `POST /api/admin/products/{product_id}/action`, `PUT /api/admin/complaints/{complaint_id}`, `GET /api/health`

## 7. Automated End-to-End Tests

Run the full suite (uses an isolated `campus_commerce_v2_pytest` test database):
```powershell
cd campus-commerce
pytest tests -v
```
