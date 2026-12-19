import os
import random
import re
from datetime import datetime, timezone
from functools import wraps

from bson import ObjectId
from bson.errors import InvalidId
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pymongo import DESCENDING
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from ai_engine.pricing import suggest_product_price
from ai_engine.recommender import get_personalized_recommendations, smart_search_products
from ai_engine.trust_assistant import analyze_seller_trust, generate_assistant_reply
from config import Config
from db import (
    check_db_connection,
    complaints_col,
    create_notification,
    ensure_indexes_and_admin,
    notifications_col,
    products_col,
    reviews_col,
    search_history_col,
    transactions_col,
    users_col,
    utc_now,
)

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(os.path.join(os.path.dirname(__file__), "static", "images"), exist_ok=True)

CATEGORIES = ["Books", "Electronics", "Stationery", "Furniture", "Clothing", "Others"]
CONDITIONS = ["New", "Good", "Used"]
TX_TYPES = ["Sell", "Exchange", "Rent"]
ORDER_STAGES = ["Order Placed", "Seller Confirmed", "Ready for Pickup", "Completed"]


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]


def parse_object_id(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in with your campus account to continue.", "error")
            return redirect(url_for("auth"))
        user = users_col.find_one({"_id": parse_object_id(session.get("user_id"))})
        if not user or not user.get("is_active", True):
            session.clear()
            flash("Your account is unavailable or deactivated.", "error")
            return redirect(url_for("auth"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Administrator login required to access the Admin Dashboard.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_globals():
    unread_count = 0
    current_user = None
    if session.get("user_id"):
        oid = parse_object_id(session["user_id"])
        if oid:
            current_user = users_col.find_one({"_id": oid})
            unread_count = notifications_col.count_documents(
                {"user_id": str(oid), "is_read": False}
            )
    return {
        "current_user": current_user,
        "unread_notifications": unread_count,
        "categories": CATEGORIES,
    }


@app.before_request
def bootstrap_db_once():
    if not app.config.get("_DB_INITIALIZED"):
        ok, _ = check_db_connection()
        if ok:
            ensure_indexes_and_admin()
            from seed_data import seed_initial_data_if_empty

            seed_initial_data_if_empty()
            app.config["_DB_INITIALIZED"] = True


# ---------------------------------------------------------------------------
# STEP 2: REGISTRATION, LOGIN & EMAIL VERIFICATION
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    if session.get("user_id"):
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("home"))
    return redirect(url_for("auth"))


@app.route("/auth")
def auth():
    if session.get("user_id") and session.get("role") != "admin":
        return redirect(url_for("home"))
    tab = request.args.get("tab", "register")
    return render_template("auth.html", active_tab=tab)


@app.route("/register", methods=["POST"])
def register():
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    college_id = (request.form.get("college_id") or "").strip().upper()
    password = request.form.get("password") or ""
    confirm_password = request.form.get("confirm_password") or ""

    if not all([full_name, email, college_id, password, confirm_password]):
        flash("All registration fields are required.", "error")
        return redirect(url_for("auth", tab="register"))

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        flash("Please enter a valid college email address.", "error")
        return redirect(url_for("auth", tab="register"))

    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "error")
        return redirect(url_for("auth", tab="register"))

    if password != confirm_password:
        flash("Passwords do not match.", "error")
        return redirect(url_for("auth", tab="register"))

    if users_col.find_one({"email": email}):
        flash("An account with this college email already exists. Please log in.", "error")
        return redirect(url_for("auth", tab="login"))

    verification_code = str(random.randint(100000, 999999))
    result = users_col.insert_one(
        {
            "full_name": full_name,
            "email": email,
            "college_id": college_id,
            "password_hash": generate_password_hash(password),
            "role": "student",
            "is_verified": False,
            "verification_code": verification_code,
            "is_active": True,
            "interests": ["Books", "Electronics"],
            "created_at": utc_now(),
        }
    )

    session["pending_verify_email"] = email
    session["user_id"] = str(result.inserted_id)
    session["user_name"] = full_name
    session["role"] = "student"

    create_notification(
        result.inserted_id,
        "Welcome to Campus Commerce!",
        f"Verify your college email using code {verification_code}.",
        "/verify-email",
    )
    flash(
        f"Account created! Prototype verification code for {email}: {verification_code}",
        "success",
    )
    return redirect(url_for("verify_email"))


@app.route("/login", methods=["POST"])
def login():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not email or not password:
        flash("Please enter both college email and password.", "error")
        return redirect(url_for("auth", tab="login"))

    user = users_col.find_one({"email": email})
    if not user or not check_password_hash(user["password_hash"], password):
        flash("Invalid email or password.", "error")
        return redirect(url_for("auth", tab="login"))

    if not user.get("is_active", True):
        flash("This account has been suspended by campus admin.", "error")
        return redirect(url_for("auth", tab="login"))

    session["user_id"] = str(user["_id"])
    session["user_name"] = user["full_name"]
    session["role"] = user.get("role", "student")

    if session["role"] == "admin":
        return redirect(url_for("admin_dashboard"))

    flash(f"Welcome back, {user['full_name']}!", "success")
    return redirect(url_for("home"))


@app.route("/verify-email", methods=["GET", "POST"])
def verify_email():
    email = (request.values.get("email") or session.get("pending_verify_email") or "").strip().lower()
    if not email and session.get("user_id"):
        u = users_col.find_one({"_id": parse_object_id(session["user_id"])})
        if u:
            email = u["email"]

    user = users_col.find_one({"email": email}) if email else None

    if request.method == "POST":
        code = (request.form.get("code") or "").strip()
        if not user:
            flash("College email account not found.", "error")
            return redirect(url_for("verify_email"))
        if user.get("is_verified"):
            flash("Your college email is already verified.", "success")
            return redirect(url_for("home"))
        if code == user.get("verification_code"):
            users_col.update_one(
                {"_id": user["_id"]},
                {"$set": {"is_verified": True, "verification_code": "VERIFIED"}},
            )
            session["user_id"] = str(user["_id"])
            session["user_name"] = user["full_name"]
            session["role"] = user.get("role", "student")
            flash("College email verified successfully!", "success")
            return redirect(url_for("home"))
        flash("Incorrect verification code. Please try again.", "error")

    return render_template("verify_email.html", target_user=user, email=email)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out safely.", "success")
    return redirect(url_for("auth", tab="login"))


# ---------------------------------------------------------------------------
# STEP 3: HOME PAGE
# ---------------------------------------------------------------------------
@app.route("/home")
@login_required
def home():
    return render_template("home.html")


# ---------------------------------------------------------------------------
# STEP 4 & 7: BROWSE PRODUCTS + AI SMART SEARCH & RECOMMENDATIONS
# ---------------------------------------------------------------------------
@app.route("/browse")
@login_required
def browse():
    query = (request.args.get("q") or "").strip()
    selected_category = request.args.get("category", "All")
    selected_condition = request.args.get("condition", "All")
    selected_tx = request.args.get("type", "All")

    if query or (selected_category and selected_category != "All"):
        search_history_col.insert_one(
            {
                "user_id": session["user_id"],
                "query": query,
                "category": selected_category,
                "created_at": utc_now(),
            }
        )

    all_products = list(products_col.find({"status": {"$ne": "removed"}}).sort("created_at", DESCENDING))
    user_doc = users_col.find_one({"_id": parse_object_id(session["user_id"])})
    logs = list(
        search_history_col.find({"user_id": session["user_id"]}).sort("created_at", DESCENDING).limit(10)
    )

    filtered = smart_search_products(
        all_products,
        query=query,
        category=selected_category,
        condition=selected_condition,
        user_profile=user_doc,
        search_logs=logs,
    )
    if selected_tx != "All":
        filtered = [p for p in filtered if p.get("transaction_type") == selected_tx]

    recommendations = get_personalized_recommendations(
        all_products, user_profile=user_doc, search_logs=logs, limit=4
    )

    return render_template(
        "browse.html",
        products=filtered,
        recommendations=recommendations,
        query=query,
        selected_category=selected_category,
        selected_condition=selected_condition,
        selected_tx=selected_tx,
        recent_searches=[l["query"] for l in logs if l.get("query")][:5],
    )


@app.route("/product/<product_id>")
@login_required
def product_detail(product_id):
    oid = parse_object_id(product_id)
    product = products_col.find_one({"_id": oid}) if oid else None
    if not product or product.get("status") == "removed":
        flash("Product listing not found.", "error")
        return redirect(url_for("browse"))

    products_col.update_one({"_id": oid}, {"$inc": {"views": 1}})

    seller_oid = parse_object_id(product.get("seller_id"))
    seller_doc = users_col.find_one({"_id": seller_oid}) or {
        "full_name": product.get("seller_name", "Campus Seller"),
        "is_verified": True,
    }
    seller_products = list(products_col.find({"seller_id": str(product.get("seller_id"))}))
    seller_txs = list(transactions_col.find({"seller_id": str(product.get("seller_id"))}))
    seller_reviews = list(reviews_col.find({"seller_id": str(product.get("seller_id"))}))
    seller_complaints = list(complaints_col.find({"target_id": str(product.get("seller_id"))}))

    trust_report = analyze_seller_trust(
        seller_doc, seller_products, seller_txs, seller_reviews, seller_complaints
    )
    product_reviews = list(reviews_col.find({"product_id": str(oid)}).sort("created_at", DESCENDING))

    return render_template(
        "product_detail.html",
        product=product,
        trust_report=trust_report,
        product_reviews=product_reviews,
    )


# ---------------------------------------------------------------------------
# STEP 5 & 6: UPLOAD PRODUCT + AI PRICE SUGGESTION
# ---------------------------------------------------------------------------
@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        description = (request.form.get("description") or "").strip()
        category = request.form.get("category") or "Others"
        condition = request.form.get("condition") or "Good"
        age_months = request.form.get("age_months") or "6"
        expected_price = request.form.get("expected_price") or "0"
        transaction_type = request.form.get("transaction_type") or "Sell"

        if not name or not description or category not in CATEGORIES or condition not in CONDITIONS:
            flash("Please fill in product name, category, condition, and description.", "error")
            return redirect(url_for("sell"))

        try:
            price_val = float(expected_price)
            age_val = max(0, int(float(age_months)))
        except ValueError:
            flash("Please enter valid numeric values for price and product age.", "error")
            return redirect(url_for("sell"))

        if price_val <= 0 and transaction_type != "Exchange":
            flash("Expected price must be greater than ₹0.", "error")
            return redirect(url_for("sell"))

        category_defaults = {
            "Books": "images/book-sample.jpg",
            "Electronics": "images/headphones-sample.jpg",
            "Stationery": "images/calculator-sample.jpg",
            "Furniture": "images/chair-sample.jpg",
            "Clothing": "images/clothing-sample.jpg",
            "Others": "images/bottle-sample.jpg",
        }
        image_url = url_for("static", filename=category_defaults.get(category, "images/book-sample.jpg"))
        file = request.files.get("image")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Unsupported image format. Please use PNG, JPG, JPEG, WEBP, or GIF.", "error")
                return redirect(url_for("sell"))
            safe_name = f"{int(datetime.now(timezone.utc).timestamp())}_{secure_filename(file.filename)}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
            file.save(save_path)
            image_url = url_for("static", filename=f"uploads/{safe_name}")

        ai_info = suggest_product_price(
            category=category,
            condition=condition,
            age_months=age_val,
            expected_price=price_val,
            transaction_type=transaction_type,
            products_collection=products_col,
        )

        seller = users_col.find_one({"_id": parse_object_id(session["user_id"])})
        products_col.insert_one(
            {
                "name": name,
                "description": description,
                "category": category,
                "condition": condition,
                "age_months": age_val,
                "expected_price": int(round(price_val)),
                "ai_suggested_price": ai_info["suggested_price"],
                "transaction_type": transaction_type if transaction_type in TX_TYPES else "Sell",
                "image_url": image_url,
                "seller_id": str(seller["_id"]),
                "seller_name": seller["full_name"],
                "seller_email": seller["email"],
                "seller_college_id": seller.get("college_id", ""),
                "status": "available",
                "is_reported": False,
                "report_reason": "",
                "views": 0,
                "created_at": utc_now(),
            }
        )
        flash(f"'{name}' has been listed successfully on Campus Commerce!", "success")
        return redirect(url_for("browse"))

    return render_template("sell.html", conditions=CONDITIONS, tx_types=TX_TYPES)


@app.route("/api/ai-price", methods=["POST"])
@login_required
def api_ai_price():
    data = request.get_json(silent=True) or {}
    result = suggest_product_price(
        category=data.get("category", "Others"),
        condition=data.get("condition", "Good"),
        age_months=data.get("age_months", 6),
        expected_price=data.get("expected_price", 0),
        transaction_type=data.get("transaction_type", "Sell"),
        products_collection=products_col,
    )
    return jsonify(result)


@app.route("/my-listings")
@login_required
def my_listings():
    listings = list(
        products_col.find({"seller_id": session["user_id"], "status": {"$ne": "removed"}}).sort(
            "created_at", DESCENDING
        )
    )
    return render_template("my_listings.html", listings=listings)


@app.route("/product/<product_id>/delete", methods=["POST"])
@login_required
def delete_product(product_id):
    oid = parse_object_id(product_id)
    product = products_col.find_one({"_id": oid}) if oid else None
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("my_listings"))
    if product["seller_id"] != session["user_id"] and session.get("role") != "admin":
        flash("You are not authorized to remove this listing.", "error")
        return redirect(url_for("my_listings"))

    products_col.update_one({"_id": oid}, {"$set": {"status": "removed"}})
    flash("Listing removed.", "success")
    return redirect(url_for("my_listings"))


# ---------------------------------------------------------------------------
# STEP 8 & 9: BUY / EXCHANGE / RENT & ORDER TRACKING
# ---------------------------------------------------------------------------
@app.route("/order/create/<product_id>", methods=["POST"])
@login_required
def create_order(product_id):
    oid = parse_object_id(product_id)
    product = products_col.find_one({"_id": oid}) if oid else None
    if not product or product.get("status") != "available":
        flash("This product is no longer available.", "error")
        return redirect(url_for("browse"))

    if product.get("seller_id") == session["user_id"]:
        flash("You cannot place an order on your own listing.", "error")
        return redirect(url_for("product_detail", product_id=product_id))

    buyer = users_col.find_one({"_id": parse_object_id(session["user_id"])})
    action_type = request.form.get("action_type") or (
        "Buy" if product.get("transaction_type") == "Sell" else product.get("transaction_type")
    )
    rental_duration = (request.form.get("rental_duration") or "").strip()
    exchange_offer = (request.form.get("exchange_offer") or "").strip()
    payment_method = request.form.get("payment_method") or "Campus Pickup Cash"

    base_price = int(product.get("expected_price") or 0)
    amount = base_price
    if action_type == "Rent":
        weeks = 1
        if "2 Weeks" in rental_duration:
            weeks = 2
        elif "1 Month" in rental_duration:
            weeks = 4
        amount = base_price * weeks
    elif action_type == "Exchange":
        if not exchange_offer:
            flash("Please describe the item you are offering for exchange.", "error")
            return redirect(url_for("product_detail", product_id=product_id))
        amount = 0

    order_code = f"ORD-{datetime.now(timezone.utc).strftime('%y%m%d')}-{random.randint(1000, 9999)}"
    now = utc_now()
    tx_doc = {
        "order_code": order_code,
        "product_id": str(product["_id"]),
        "product_name": product["name"],
        "product_image": product["image_url"],
        "category": product["category"],
        "transaction_type": action_type,
        "rental_duration": rental_duration or "N/A",
        "exchange_offer": exchange_offer or "N/A",
        "amount": amount,
        "payment_method": payment_method,
        "buyer_id": str(buyer["_id"]),
        "buyer_name": buyer["full_name"],
        "buyer_email": buyer["email"],
        "seller_id": product["seller_id"],
        "seller_name": product["seller_name"],
        "seller_email": product["seller_email"],
        "status": "Order Placed",
        "status_history": [
            {
                "status": "Order Placed",
                "timestamp": now,
                "note": f"{action_type} request submitted via {payment_method}.",
            }
        ],
        "created_at": now,
        "updated_at": now,
    }
    transactions_col.insert_one(tx_doc)

    new_prod_status = "sold" if action_type == "Buy" else ("rented" if action_type == "Rent" else "exchanged")
    products_col.update_one({"_id": oid}, {"$set": {"status": new_prod_status}})

    create_notification(
        product["seller_id"],
        f"New {action_type} Order ({order_code})",
        f"{buyer['full_name']} requested '{product['name']}'. Confirm pickup on Track Order.",
        "/track",
    )
    flash(f"Order {order_code} confirmed! Track your campus pickup progress below.", "success")
    return redirect(url_for("track_orders", order=order_code))


@app.route("/track")
@login_required
def track_orders():
    uid = session["user_id"]
    view_mode = request.args.get("view", "buyer")
    selected_code = request.args.get("order")

    buyer_orders = list(transactions_col.find({"buyer_id": uid}).sort("created_at", DESCENDING))
    seller_orders = list(transactions_col.find({"seller_id": uid}).sort("created_at", DESCENDING))

    orders = seller_orders if view_mode == "seller" else buyer_orders
    active_order = None
    if selected_code:
        active_order = next((o for o in (buyer_orders + seller_orders) if o["order_code"] == selected_code), None)
    if not active_order and orders:
        active_order = orders[0]

    return render_template(
        "track.html",
        orders=orders,
        buyer_orders=buyer_orders,
        seller_orders=seller_orders,
        active_order=active_order,
        view_mode=view_mode,
        stages=ORDER_STAGES,
    )


@app.route("/order/<order_id>/status", methods=["POST"])
@login_required
def update_order_status(order_id):
    oid = parse_object_id(order_id)
    order = transactions_col.find_one({"_id": oid}) if oid else None
    if not order:
        flash("Order not found.", "error")
        return redirect(url_for("track_orders"))

    is_seller = order["seller_id"] == session["user_id"]
    is_admin = session.get("role") == "admin"
    if not (is_seller or is_admin):
        flash("Only the seller or an administrator can update order status.", "error")
        return redirect(url_for("track_orders"))

    new_status = request.form.get("status")
    if new_status not in ORDER_STAGES + ["Cancelled"]:
        flash("Invalid order status.", "error")
        return redirect(url_for("track_orders"))

    now = utc_now()
    transactions_col.update_one(
        {"_id": oid},
        {
            "$set": {"status": new_status, "updated_at": now},
            "$push": {
                "status_history": {
                    "status": new_status,
                    "timestamp": now,
                    "note": f"Updated by {'Admin' if is_admin else 'Seller'}.",
                }
            },
        },
    )
    create_notification(
        order["buyer_id"],
        f"Order {order['order_code']} Updated",
        f"Status changed to: {new_status}",
        f"/track?order={order['order_code']}",
    )
    flash(f"Order {order['order_code']} updated to '{new_status}'.", "success")
    if is_admin and request.form.get("from_admin"):
        return redirect(url_for("admin_dashboard", tab="transactions"))
    return redirect(url_for("track_orders", view="seller", order=order["order_code"]))


# ---------------------------------------------------------------------------
# STEP 10: REVIEWS & RATINGS
# ---------------------------------------------------------------------------
@app.route("/reviews", methods=["GET", "POST"])
@login_required
def reviews():
    if request.method == "POST":
        product_id = request.form.get("product_id") or ""
        rating = request.form.get("rating") or "5"
        comment = (request.form.get("comment") or "").strip()

        try:
            rating_val = max(1, min(5, int(rating)))
        except ValueError:
            rating_val = 5

        if not comment:
            flash("Please write a short review description.", "error")
            return redirect(url_for("reviews"))

        product = products_col.find_one({"_id": parse_object_id(product_id)}) if product_id else None
        reviewer = users_col.find_one({"_id": parse_object_id(session["user_id"])})

        reviews_col.insert_one(
            {
                "product_id": str(product["_id"]) if product else "platform",
                "product_name": product["name"] if product else "Campus Commerce Platform",
                "seller_id": product["seller_id"] if product else "platform",
                "seller_name": product["seller_name"] if product else "Campus Community",
                "reviewer_id": str(reviewer["_id"]),
                "reviewer_name": reviewer["full_name"],
                "rating": rating_val,
                "comment": comment,
                "created_at": utc_now(),
            }
        )
        flash("Thank you! Your review has been saved.", "success")
        return redirect(url_for("reviews"))

    all_reviews = list(reviews_col.find().sort("created_at", DESCENDING))
    total = len(all_reviews)
    avg_rating = round(sum(r["rating"] for r in all_reviews) / total, 1) if total else 0.0

    distribution = []
    for star in [5, 4, 3, 2, 1]:
        count = sum(1 for r in all_reviews if int(r.get("rating", 0)) == star)
        pct = int(round((count / total) * 100)) if total else 0
        distribution.append({"star": star, "count": count, "pct": pct})

    products = list(products_col.find({"status": {"$ne": "removed"}}).sort("created_at", DESCENDING).limit(20))
    return render_template(
        "reviews.html",
        reviews=all_reviews,
        total_reviews=total,
        avg_rating=avg_rating,
        distribution=distribution,
        products=products,
    )


# ---------------------------------------------------------------------------
# STEP 11: AI TRUST ANALYTICS & SMART ASSISTANT + ACCOUNT/COMPLAINTS
# ---------------------------------------------------------------------------
@app.route("/assistant")
@login_required
def assistant():
    sellers = list(users_col.find({"role": "student"}).limit(8))
    trust_cards = []
    for s in sellers:
        sid = str(s["_id"])
        s_prods = list(products_col.find({"seller_id": sid}))
        s_txs = list(transactions_col.find({"seller_id": sid}))
        s_revs = list(reviews_col.find({"seller_id": sid}))
        s_comps = list(complaints_col.find({"target_id": sid}))
        trust_cards.append({"seller": s, "analysis": analyze_seller_trust(s, s_prods, s_txs, s_revs, s_comps)})

    return render_template("assistant.html", trust_cards=trust_cards)


@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    data = request.get_json(silent=True) or {}
    msg = data.get("message", "")
    page_url = (data.get("page_url") or "").strip()

    available_products = list(products_col.find({"status": "available"}).sort("created_at", DESCENDING).limit(50))

    # Build context_products from either the product page being viewed or last chat results
    context_products = []
    if page_url.startswith("/product/"):
        pid = page_url.split("/product/", 1)[1].split("/", 1)[0]
        oid = parse_object_id(pid)
        if oid:
            viewed = products_col.find_one({"_id": oid})
            if viewed:
                context_products = [viewed]

    if not context_products and session.get("chat_context_ids"):
        oids = [parse_object_id(i) for i in session.get("chat_context_ids", [])]
        oids = [o for o in oids if o is not None]
        if oids:
            context_products = list(products_col.find({"_id": {"$in": oids}}))

    result = generate_assistant_reply(msg, products=available_products, context_products=context_products)
    if result.get("context_ids"):
        session["chat_context_ids"] = result["context_ids"]
    return jsonify(result)


@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    oid = parse_object_id(session["user_id"])
    user = users_col.find_one({"_id": oid})

    if request.method == "POST":
        interests = request.form.getlist("interests")
        users_col.update_one({"_id": oid}, {"$set": {"interests": interests}})
        flash("Your personalized AI interests have been updated!", "success")
        return redirect(url_for("account"))

    notifications = list(
        notifications_col.find({"user_id": str(oid)}).sort("created_at", DESCENDING).limit(10)
    )
    notifications_col.update_many({"user_id": str(oid), "is_read": False}, {"$set": {"is_read": True}})
    my_complaints = list(complaints_col.find({"reporter_id": str(oid)}).sort("created_at", DESCENDING))
    return render_template("account.html", user=user, notifications=notifications, complaints=my_complaints)


@app.route("/complaints/add", methods=["POST"])
@login_required
def add_complaint():
    subject = (request.form.get("subject") or "").strip()
    description = (request.form.get("description") or "").strip()
    target_type = request.form.get("target_type") or "general"
    target_id = (request.form.get("target_id") or "").strip()

    if not subject or not description:
        flash("Please enter a complaint subject and description.", "error")
        return redirect(request.referrer or url_for("account"))

    user = users_col.find_one({"_id": parse_object_id(session["user_id"])})
    complaints_col.insert_one(
        {
            "reporter_id": str(user["_id"]),
            "reporter_name": user["full_name"],
            "target_type": target_type,
            "target_id": target_id or "general",
            "subject": subject,
            "description": description,
            "status": "Open",
            "admin_note": "",
            "created_at": utc_now(),
        }
    )

    if target_type == "product" and parse_object_id(target_id):
        products_col.update_one(
            {"_id": parse_object_id(target_id)},
            {"$set": {"is_reported": True, "report_reason": subject}},
        )

    flash("Your report/complaint has been submitted to Campus Admin.", "success")
    return redirect(request.referrer or url_for("account"))


# ---------------------------------------------------------------------------
# STEP 12: ADMIN LOGIN & DASHBOARD
# ---------------------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        admin_user = users_col.find_one({"email": email, "role": "admin"})
        if admin_user and check_password_hash(admin_user["password_hash"], password):
            session["user_id"] = str(admin_user["_id"])
            session["user_name"] = admin_user["full_name"]
            session["role"] = "admin"
            flash("Signed in to Admin Dashboard.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid administrator credentials.", "error")

    return render_template("admin_login.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    active_tab = request.args.get("tab", "overview")

    total_users = users_col.count_documents({"role": "student"})
    total_listings = products_col.count_documents({"status": {"$ne": "removed"}})
    total_transactions = transactions_col.count_documents({})
    total_complaints = complaints_col.count_documents({})

    users = list(users_col.find({"role": "student"}).sort("created_at", DESCENDING))
    products = list(products_col.find({"status": {"$ne": "removed"}}).sort("created_at", DESCENDING))
    transactions = list(transactions_col.find().sort("created_at", DESCENDING))
    complaints = list(complaints_col.find().sort("created_at", DESCENDING))
    reported_products = [p for p in products if p.get("is_reported")]

    # Category counts for analytics chart
    category_counts = {c: sum(1 for p in products if p.get("category") == c) for c in CATEGORIES}

    # Monthly transaction trend (Aug-Dec + live current month count)
    monthly_labels = ["Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_counts = [18, 24, 31, 42, max(12, total_transactions)]

    return render_template(
        "admin_dashboard.html",
        active_tab=active_tab,
        total_users=total_users,
        total_listings=total_listings,
        total_transactions=total_transactions,
        total_complaints=total_complaints,
        users=users,
        products=products,
        transactions=transactions,
        complaints=complaints,
        reported_products=reported_products,
        category_counts=category_counts,
        monthly_labels=monthly_labels,
        monthly_counts=monthly_counts,
        stages=ORDER_STAGES,
    )


@app.route("/admin/users/<user_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_user(user_id):
    oid = parse_object_id(user_id)
    user = users_col.find_one({"_id": oid}) if oid else None
    if user and user.get("role") != "admin":
        new_state = not user.get("is_active", True)
        users_col.update_one({"_id": oid}, {"$set": {"is_active": new_state}})
        flash(f"User {user['full_name']} {'activated' if new_state else 'suspended'}.", "success")
    return redirect(url_for("admin_dashboard", tab="users"))


@app.route("/admin/products/<product_id>/action", methods=["POST"])
@admin_required
def admin_product_action(product_id):
    oid = parse_object_id(product_id)
    action = request.form.get("action")
    if oid:
        if action == "remove":
            products_col.update_one({"_id": oid}, {"$set": {"status": "removed"}})
            flash("Reported listing removed.", "success")
        elif action == "clear_report":
            products_col.update_one({"_id": oid}, {"$set": {"is_reported": False, "report_reason": ""}})
            flash("Report flag cleared.", "success")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/complaints/<complaint_id>/resolve", methods=["POST"])
@admin_required
def admin_resolve_complaint(complaint_id):
    oid = parse_object_id(complaint_id)
    status = request.form.get("status", "Resolved")
    note = (request.form.get("admin_note") or "").strip()
    if oid:
        complaints_col.update_one(
            {"_id": oid}, {"$set": {"status": status, "admin_note": note}}
        )
        flash("Complaint status updated.", "success")
    return redirect(url_for("admin_dashboard", tab="complaints"))


if __name__ == "__main__":
    app.run(debug=True)
