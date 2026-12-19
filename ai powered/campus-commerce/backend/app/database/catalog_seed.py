"""Second-hand college products starter catalog (44 unique items with 44 distinct images across 7 categories)."""

from datetime import timedelta

SECONDHAND_CATEGORIES = [
    "Clothing & Fashion",
    "Stationery & Study Supplies",
    "Electronics & Gadgets",
    "Books & Educational Materials",
    "Hostel Essentials",
    "Sports & Fitness",
    "Bags & Accessories",
]


def build_secondhand_catalog(now) -> list[dict]:
    # (id, seller, name, category, brand, orig, sell, condition, age_mo, listing_type, img, desc, pop)
    specs = [
        # A. Clothing & Fashion (7 distinct items & 7 distinct images)
        ("PRD-1001", "KITSE7", "Campus Cotton T-Shirts (Pack of 2)", "Clothing & Fashion", "Allen Solly", 600, 250, "Good", 5, "Sell", "/assets/items/tshirt.svg", "Clean breathable cotton crew-neck college t-shirts, gently washed.", 88),
        ("PRD-1002", "KITS5F6", "Formal & Casual College Shirts", "Clothing & Fashion", "Peter England", 900, 350, "Very Good", 4, "Sell", "/assets/items/shirt.svg", "Crisp placement & seminar shirt in size M, worn a few times.", 82),
        ("PRD-1003", "KITS19", "Slim-Fit Denim Jeans (Size 32)", "Clothing & Fashion", "Levi's", 1500, 600, "Good", 7, "Sell", "/assets/items/jeans.svg", "Dark-wash comfortable denim jeans, zero tears or fading.", 79),
        ("PRD-1004", "KITS20", "Winter Campus Hoodie (Fleece)", "Clothing & Fashion", "CampusWear", 1500, 650, "Like New", 3, "Exchange", "/assets/clothing-sample.jpg", "Warm fleece college hoodie, ideal for evening classes or exchange.", 95),
        ("PRD-1005", "KITSE7", "Windcheater Varsity Jacket", "Clothing & Fashion", "Puma", 2000, 800, "Very Good", 5, "Sell", "/assets/items/jacket.svg", "Lightweight navy varsity jacket with zip pockets.", 86),
        ("PRD-1006", "KITS5F6", "Casual Campus Sneakers (UK 9)", "Clothing & Fashion", "Red Tape", 2000, 800, "Good", 6, "Sell", "/assets/shoes-sample.jpg", "Clean white & navy sneakers worn mainly indoors.", 91),
        ("PRD-1007", "KITS19", "College Fest Kurta Set (Traditional Wear)", "Clothing & Fashion", "Manyavar", 1500, 600, "Like New", 2, "Rent", "/assets/items/kurta.svg", "Worn once for annual cultural fest; available to buy or rent.", 84),

        # B. Stationery & Study Supplies (6 distinct items & 6 distinct images)
        ("PRD-1008", "KITS20", "Casio Scientific Calculator FX-991EX", "Stationery & Study Supplies", "Casio", 900, 450, "Very Good", 4, "Sell", "/assets/calculator-sample.jpg", "Official exam-approved scientific calculator in great working condition.", 99),
        ("PRD-1009", "KITSE7", "Complete Metal Geometry Box", "Stationery & Study Supplies", "Classmate", 250, 100, "Good", 6, "Sell", "/assets/stationery-sample.jpg", "Sturdy compass, divider, protractor, and scale set.", 74),
        ("PRD-1010", "KITS5F6", "Engineering Mini Drafter + Case", "Stationery & Study Supplies", "Omega", 600, 250, "Very Good", 5, "Rent", "/assets/items/drafter.svg", "Smooth clamping engineering graphics drafter with carry cover.", 92),
        ("PRD-1011", "KITS19", "Technical Drawing Instruments Set", "Stationery & Study Supplies", "Camlin", 500, 200, "Good", 6, "Sell", "/assets/items/drawing.svg", "Set-squares, French curves, and precision drafting pencils.", 71),
        ("PRD-1012", "KITS20", "Rechargeable Study Lamp (Desk Clip)", "Stationery & Study Supplies", "Philips", 700, 300, "Very Good", 4, "Sell", "/assets/lamp-sample.jpg", "3-level brightness LED desk lamp with USB charging cable.", 94),
        ("PRD-1013", "KITSE7", "Exam Writing Clipboard (A4 Acrylic)", "Stationery & Study Supplies", "Solo", 150, 60, "Used", 9, "Sell", "/assets/items/clipboard.svg", "Lightweight transparent exam pad with strong steel clip.", 68),

        # C. Electronics & Gadgets (7 distinct items & 7 distinct images)
        ("PRD-1014", "KITS5F6", "Student Coding Laptop (i5 / 8GB / 512GB)", "Electronics & Gadgets", "HP", 45000, 25000, "Very Good", 12, "Sell", "/assets/laptop-sample.jpg", "Fast SSD student ultrabook with original charger, great for coding & labs.", 98),
        ("PRD-1015", "KITS19", "USB Mechanical-Feel Keyboard", "Electronics & Gadgets", "Logitech", 800, 350, "Good", 7, "Sell", "/assets/items/keyboard.svg", "Quiet tactile USB keyboard for hostel coding setups.", 80),
        ("PRD-1016", "KITS20", "Wireless Optical Mouse", "Electronics & Gadgets", "HP", 500, 200, "Very Good", 5, "Sell", "/assets/items/mouse.svg", "Smooth 1600 DPI wireless mouse with nano USB receiver.", 83),
        ("PRD-1017", "KITSE7", "Over-Ear Bluetooth Headphones", "Electronics & Gadgets", "boAt", 1500, 600, "Good", 8, "Exchange", "/assets/headphones-sample.jpg", "Deep-bass wireless headphones with 25h battery backup.", 96),
        ("PRD-1018", "KITS5F6", "Portable Bluetooth Speaker (10W)", "Electronics & Gadgets", "JBL", 1500, 600, "Very Good", 6, "Sell", "/assets/items/speaker.svg", "Compact waterproof speaker, crisp sound for hostel rooms.", 85),
        ("PRD-1019", "KITS19", "20000mAh Fast-Charging Power Bank", "Electronics & Gadgets", "Mi", 1500, 650, "Good", 7, "Sell", "/assets/items/powerbank.svg", "Dual USB + Type-C 18W power bank, holds full charge.", 89),
        ("PRD-1020", "KITS20", "10.4-inch Study & Note-Taking Tablet", "Electronics & Gadgets", "Samsung", 15000, 8000, "Like New", 5, "Sell", "/assets/phone-sample.jpg", "Crisp display tablet ideal for PDF notes & GATE lecture videos.", 93),

        # D. Books & Educational Materials (6 distinct items & 6 distinct images)
        ("PRD-1021", "KITSE7", "Engineering Textbooks (DSA & OS Set)", "Books & Educational Materials", "Pearson", 800, 350, "Good", 8, "Sell", "/assets/book-sample.jpg", "Core semester engineering textbooks with neat margin summaries.", 97),
        ("PRD-1022", "KITS5F6", "Programming Books (Python, C & Java)", "Books & Educational Materials", "O'Reilly", 600, 250, "Very Good", 6, "Exchange", "/assets/items/book-code.svg", "Clean programming textbooks covering OOP, DS, and coding prep.", 90),
        ("PRD-1023", "KITS19", "Engineering Mathematics Books (M1–M3)", "Books & Educational Materials", "S. Chand", 500, 200, "Good", 9, "Sell", "/assets/items/book-math.svg", "Solved question banks and complete calculus/matrices chapters.", 77),
        ("PRD-1024", "KITS20", "Quantitative Aptitude Books (Placement)", "Books & Educational Materials", "R.S. Aggarwal", 400, 150, "Good", 7, "Sell", "/assets/items/book-aptitude.svg", "Essential placement & campus recruitment aptitude practice book.", 87),
        ("PRD-1025", "KITSE7", "Competitive Exam Books (GATE / GRE Prep)", "Books & Educational Materials", "Made Easy", 700, 300, "Very Good", 5, "Sell", "/assets/items/book-gate.svg", "Topic-wise previous year questions and formula handbook.", 85),
        ("PRD-1026", "KITS5F6", "Standard CSE Reference Books", "Books & Educational Materials", "McGraw Hill", 900, 400, "Like New", 4, "Sell", "/assets/items/book-ref.svg", "Barely used reference edition for Computer Networks & DBMS.", 81),

        # E. Hostel Essentials (6 distinct items & 6 distinct images)
        ("PRD-1027", "KITS19", "High-Speed Hostel Table Fan", "Hostel Essentials", "Usha", 1800, 800, "Very Good", 6, "Sell", "/assets/items/tablefan.svg", "Quiet 3-speed personal table fan ideal for summer hostel nights.", 90),
        ("PRD-1028", "KITS20", "1.5L Stainless Steel Electric Kettle", "Hostel Essentials", "Prestige", 1000, 450, "Good", 7, "Sell", "/assets/kettle-sample.jpg", "Auto shut-off electric kettle for tea, coffee, and instant noodles.", 95),
        ("PRD-1029", "KITSE7", "Lockable Plastic Storage Box (45L)", "Hostel Essentials", "Cello", 500, 200, "Good", 8, "Sell", "/assets/items/storagebox.svg", "Under-bed hostel storage container with snap lid.", 72),
        ("PRD-1030", "KITS5F6", "Foldable Mesh Laundry Basket", "Hostel Essentials", "HomeStyler", 300, 120, "Used", 10, "Sell", "/assets/items/laundry.svg", "Compact pop-up laundry hamper, easy to store beside wardrobe.", 65),
        ("PRD-1031", "KITS19", "Flexible Gooseneck Hostel Study Lamp", "Hostel Essentials", "Wipro", 700, 300, "Very Good", 4, "Exchange", "/assets/items/gooseneck-lamp.svg", "Warm/cool eye-care mode desk lamp for late-night exam prep.", 88),
        ("PRD-1032", "KITS20", "Foldable Single Hostel Mattress", "Hostel Essentials", "Sleepwell", 2000, 700, "Good", 9, "Rent", "/assets/items/mattress.svg", "Clean foam hostel bed mattress with washable zipped cover.", 89),

        # F. Sports & Fitness (6 distinct items & 6 distinct images)
        ("PRD-1033", "KITSE7", "Graphite Badminton Racket + Cover", "Sports & Fitness", "Yonex", 1000, 400, "Very Good", 5, "Sell", "/assets/sports-sample.jpg", "Lightweight frame with fresh grip tape; great for campus courts.", 94),
        ("PRD-1034", "KITS5F6", "Kashmir Willow Cricket Bat (Full Size)", "Sports & Fitness", "SG", 1500, 600, "Good", 7, "Rent", "/assets/items/cricket.svg", "Well-knocked cricket bat ready for inter-hostel tournaments.", 86),
        ("PRD-1035", "KITS19", "Hand-Stitched Size 5 Football", "Sports & Fitness", "Nivia", 800, 350, "Good", 6, "Sell", "/assets/items/football.svg", "Standard turf football, holds air properly.", 79),
        ("PRD-1036", "KITS20", "Outdoor Grip Basketball (Size 7)", "Sports & Fitness", "Cosco", 1000, 450, "Very Good", 4, "Sell", "/assets/items/basketball.svg", "Durable rubberized court basketball with strong bounce.", 81),
        ("PRD-1037", "KITSE7", "Running & Court Sports Shoes (UK 8)", "Sports & Fitness", "Campus", 2000, 700, "Good", 8, "Sell", "/assets/items/sports-shoes.svg", "Breathable mesh sports shoes with cushioned sole.", 84),
        ("PRD-1038", "KITS5F6", "6mm Anti-Slip Yoga & Workout Mat", "Sports & Fitness", "Strauss", 600, 250, "Like New", 3, "Sell", "/assets/items/yogamat.svg", "Includes carry strap; sanitized and lightly used.", 76),

        # G. Bags & Accessories (6 distinct items & 6 distinct images)
        ("PRD-1039", "KITS19", "Water-Resistant College Backpack (32L)", "Bags & Accessories", "Wildcraft", 1200, 450, "Good", 7, "Sell", "/assets/bag-sample.svg", "Spacious 3-compartment college bag with bottle pockets.", 92),
        ("PRD-1040", "KITS20", "Padded 15.6-inch Laptop Bag", "Bags & Accessories", "American Tourister", 1500, 600, "Very Good", 5, "Sell", "/assets/items/laptopbag.svg", "Shock-proof laptop compartment + charger organizer pouch.", 89),
        ("PRD-1041", "KITSE7", "Everyday Tote & College Handbag", "Bags & Accessories", "Lavie", 1000, 350, "Good", 6, "Sell", "/assets/items/handbag.svg", "Neat structured handbag that fits notebooks and tablet.", 75),
        ("PRD-1042", "KITS5F6", "Analog Leather-Strap Wristwatch", "Bags & Accessories", "Titan", 1500, 600, "Very Good", 6, "Exchange", "/assets/items/watch.svg", "Classic formal watch for presentations & campus placements.", 83),
        ("PRD-1043", "KITS19", "Bi-Fold Slim Leather Wallet", "Bags & Accessories", "Woodland", 500, 150, "Good", 8, "Sell", "/assets/items/wallet.svg", "Compact card & ID wallet in clean brown finish.", 69),
        ("PRD-1044", "KITS20", "UV-Protected Polarized Sunglasses", "Bags & Accessories", "Fastrack", 800, 300, "Like New", 3, "Sell", "/assets/items/sunglasses.svg", "Scratch-free polarized sunglasses with hard protective case.", 78),
    ]

    docs = []
    for idx, (pid, seller, name, cat, brand, orig, sell, cond, age, ltype, img, desc, pop) in enumerate(specs):
        discount = max(0, round(((orig - sell) / max(1, orig)) * 100))
        doc = {
            "product_id": pid,
            "seller_student_id": seller,
            "product_name": name,
            "description": desc,
            "category": cat,
            "brand": brand,
            "condition": cond,
            "usage_level": "Light" if cond in ("Like New", "Very Good") else "Moderate",
            "product_age_months": age,
            "original_price": orig,
            "expected_price": sell,
            "ai_predicted_price": sell,
            "discount_pct": discount,
            "product_image": img,
            "product_images": [img],
            "availability_status": "AVAILABLE",
            "listing_type": ltype,
            "popularity_score": pop,
            "is_reported": False,
            "report_reason": "",
            "is_removed": False,
            "created_at": now - timedelta(hours=idx * 2),
        }
        if ltype == "Rent":
            doc["rental_period_unit"] = "Week"
        docs.append(doc)
    return docs
