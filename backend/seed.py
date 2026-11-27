import os
import sys
from decimal import Decimal
from datetime import datetime, timedelta

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from app.database import SessionLocal, engine, Base
import app.models  # ensure models registered
from app.models.restaurant import Restaurant, RestaurantSettings
from app.models.user import User, UserRole
from app.models.table import RestaurantTable, TableSession, TableStatus
from app.models.menu import MenuCategory, MenuItem, FoodVariant, FoodAddon, MenuItemAddon
from app.models.order import Order, OrderItem, OrderItemAddon, OrderStatusHistory, OrderStatus, PaymentStatus
from app.models.billing import Payment, PaymentMethod, Coupon
from app.models.inventory import InventoryItem, Recipe, InventoryTransaction
from app.models.review import Review
from app.utils.security import get_password_hash
from app.services.qr_service import generate_table_token, generate_qr_code_image

def seed_database():
    print("🚀 Initializing SmartDine database tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if restaurant exists
        rest = db.query(Restaurant).first()
        if not rest:
            print("🌱 Seeding Restaurant & Settings...")
            rest = Restaurant(
                name="The Charcoal Flame & Grill",
                slug="charcoal-flame",
                description="Artisanal smokehouse, gourmet comfort food, hand-tossed sourdough, and craft mocktails.",
                phone="+91 98765 43210",
                email="hello@charcoalflame.com",
                address="Plot 104, 100 Feet Road, Indiranagar, Bengaluru, Karnataka 560038",
                logo_url="/assets/images/logo.png",
                currency="INR",
                currency_symbol="₹",
                is_active=True
            )
            db.add(rest)
            db.commit()
            db.refresh(rest)

            settings = RestaurantSettings(
                restaurant_id=rest.id,
                gst_percentage=Decimal("5.00"),
                service_charge_percentage=Decimal("2.50"),
                enable_coupons=True,
                allow_table_ordering=True,
                opening_time="11:00 AM",
                closing_time="11:30 PM",
                auto_deduct_inventory=True,
                currency_symbol="₹",
                contact_phone="+91 98765 43210",
                contact_email="billing@charcoalflame.com",
                address="Plot 104, 100 Feet Road, Indiranagar, Bengaluru, Karnataka 560038"
            )
            db.add(settings)
            db.commit()
        else:
            print("ℹ️ Restaurant already present, using existing.")

        # Seed Users
        if db.query(User).count() == 0:
            print("🌱 Seeding Role-Based Users...")
            users = [
                User(
                    restaurant_id=rest.id,
                    full_name="Super Administrator",
                    email="admin@smartdine.io",
                    hashed_password=get_password_hash("Admin@1234"),
                    role=UserRole.SUPER_ADMIN,
                    phone="+91 99999 11111",
                    is_active=True
                ),
                User(
                    restaurant_id=rest.id,
                    full_name="Aditya Verma (Manager)",
                    email="manager@charcoal.com",
                    hashed_password=get_password_hash("Manager@1234"),
                    role=UserRole.RESTAURANT_ADMIN,
                    phone="+91 98888 22222",
                    is_active=True
                ),
                User(
                    restaurant_id=rest.id,
                    full_name="Chef Marco Rossi",
                    email="chef@charcoal.com",
                    hashed_password=get_password_hash("Chef@1234"),
                    role=UserRole.KITCHEN_STAFF,
                    phone="+91 97777 33333",
                    is_active=True
                ),
                User(
                    restaurant_id=rest.id,
                    full_name="Rohan Sharma (Head Waiter)",
                    email="waiter@charcoal.com",
                    hashed_password=get_password_hash("Waiter@1234"),
                    role=UserRole.WAITER,
                    phone="+91 96666 44444",
                    is_active=True
                ),
            ]
            db.add_all(users)
            db.commit()
            print("✅ Default users created: admin@smartdine.io / manager@charcoal.com / chef@charcoal.com / waiter@charcoal.com")

        # Seed Tables & QR codes
        if db.query(RestaurantTable).count() == 0:
            print("🌱 Seeding Tables & Generating QR Codes...")
            table_configs = [
                ("Table 1", 2, "Main Dining Area"),
                ("Table 2", 4, "Main Dining Area"),
                ("Table 3", 4, "Main Dining Area"),
                ("Table 4", 6, "Main Dining Area"),
                ("Table 5", 2, "Patio & Terrace"),
                ("Table 6", 4, "Patio & Terrace"),
                ("Table 7", 8, "Rooftop Sky Lounge"),
                ("Table 8", 10, "Private VIP Dining Suite"),
            ]
            canonical_tokens = {
                "Table 1": "2Eyai5J9OGu7Hcr8wCLz6gurdlCBkXme",
                "Table 2": "gPDmJl1qF45qtwnu1OZY78g0UnxB1JG0",
                "Table 3": "7xKj9LmP2qRsTuVwXyZ0123456789abc",
                "Table 4": "3mNp8QrT5vWxYzAbCdEfGhIjKlMnOpQr",
                "Table 5": "dhR72C36vwhnr-NFUKwF0BK0CupcH8L7",
                "Table 6": "4kLm9NoP2qRsTuVwXyZ0123456789def",
                "Table 7": "o6gpr9ShR1ys3GO8Wf3dx7e9BTiaqnq5",
                "Table 8": "9pQr5StU2vWxYzAbCdEfGhIjKlMnOpSt",
            }
            for t_num, cap, flr in table_configs:
                token = canonical_tokens.get(t_num, generate_table_token())
                tbl = RestaurantTable(
                    restaurant_id=rest.id,
                    table_number=t_num,
                    capacity=cap,
                    floor=flr,
                    qr_code_token=token,
                    status=TableStatus.AVAILABLE,
                    is_active=True
                )
                db.add(tbl)
                db.commit()
                db.refresh(tbl)

                qr_path = generate_qr_code_image(tbl.id, tbl.table_number, token, rest.name)
                tbl.qr_image_path = qr_path
                db.commit()
            print(f"✅ Created {len(table_configs)} tables with high-res QR codes.")

        # Seed Addons
        if db.query(FoodAddon).count() == 0:
            print("🌱 Seeding Food Add-ons...")
            addons = [
                FoodAddon(restaurant_id=rest.id, name="Extra Melted Cheddar", price=Decimal("45.00")),
                FoodAddon(restaurant_id=rest.id, name="Crispy Smoked Bacon", price=Decimal("75.00")),
                FoodAddon(restaurant_id=rest.id, name="Truffle Aioli Dip", price=Decimal("50.00")),
                FoodAddon(restaurant_id=rest.id, name="Seasoned Soft-Boiled Egg", price=Decimal("35.00")),
                FoodAddon(restaurant_id=rest.id, name="Extra Spicy Chilli Oil", price=Decimal("25.00")),
                FoodAddon(restaurant_id=rest.id, name="Avocado Slices", price=Decimal("60.00")),
            ]
            db.add_all(addons)
            db.commit()

        # Seed Categories & Menu Items
        if db.query(MenuCategory).count() == 0:
            print("🌱 Seeding Menu Categories and Food Items...")
            cats_data = [
                ("Signature Bowls & Ramen", "Chef's authentic broths and fresh handcrafted noodles", "bowl-food", 1),
                ("Gourmet Charcoal Burgers", "Smoked patties, brioche buns, and house sauces", "burger", 2),
                ("Handcrafted Pizzas", "48-hour fermented sourdough fired with oak wood", "pizza", 3),
                ("Appetizers & Starters", "Crispy, savory bites perfect for pairing", "utensils", 4),
                ("Artisan Desserts", "Decadent handcrafted sweet creations", "cake", 5),
                ("Craft Beverages & Shakes", "Chilled mocktails, shakes, and cold brews", "glass-water", 6)
            ]
            saved_cats = {}
            for name, desc, icon, order in cats_data:
                cat = MenuCategory(
                    restaurant_id=rest.id,
                    name=name,
                    description=desc,
                    icon_name=icon,
                    display_order=order,
                    is_active=True
                )
                db.add(cat)
                db.commit()
                db.refresh(cat)
                saved_cats[name] = cat

            # Sample Addon references
            all_addons = db.query(FoodAddon).all()

            # Dishes data matching inspiration UI photos
            dishes_data = [
                # Signature Bowls & Ramen
                {
                    "category": "Signature Bowls & Ramen",
                    "name": "Volcano Tonkotsu Ramen",
                    "description": "Our signature 18-hour slow simmered pork and bone broth infused with secret spicy volcano paste. Served with al-dente noodles, thick cut chashu, and ajitama egg.",
                    "base_price": Decimal("480.00"),
                    "is_veg": False,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 18,
                    "variants": [
                        ("Standard Bowl", Decimal("0.00"), True),
                        ("Monster Size (Double Meat & Noodles)", Decimal("180.00"), False)
                    ]
                },
                {
                    "category": "Signature Bowls & Ramen",
                    "name": "Pan-Seared Salmon & Quinoa Bowl",
                    "description": "Norwegian salmon fillet crisp on the outside, moist inside, served over warm fluffy quinoa, tenderstem broccoli, and lemon dill butter glaze.",
                    "base_price": Decimal("560.00"),
                    "is_veg": False,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 20,
                    "variants": [
                        ("Regular Fillet (180g)", Decimal("0.00"), True),
                        ("Double Fillet (320g)", Decimal("240.00"), False)
                    ]
                },
                # Gourmet Charcoal Burgers
                {
                    "category": "Gourmet Charcoal Burgers",
                    "name": "The Smokey Truffle Beast Burger",
                    "description": "Double grilled smash patty, aged smoked cheddar, caramelized shallots, crispy bacon, and house black truffle aioli in a buttered brioche bun.",
                    "base_price": Decimal("390.00"),
                    "is_veg": False,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 15,
                    "variants": [
                        ("Single Patty", Decimal("-60.00"), False),
                        ("Double Patty (Standard)", Decimal("0.00"), True),
                        ("Triple Patty Monster", Decimal("110.00"), False)
                    ]
                },
                {
                    "category": "Gourmet Charcoal Burgers",
                    "name": "Crispy Paneer Makhani Crunch Burger",
                    "description": "Herb-crusted cottage cheese steak glazed in rich butter makhani reduction, spiced slaw, and mint pickled red onions in potato bun.",
                    "base_price": Decimal("320.00"),
                    "is_veg": True,
                    "is_bestseller": False,
                    "image_url": "https://images.unsplash.com/photo-1550547660-d9450f859349?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 14,
                    "variants": [
                        ("Regular", Decimal("0.00"), True)
                    ]
                },
                # Handcrafted Pizzas
                {
                    "category": "Handcrafted Pizzas",
                    "name": "Wood-Fired Margherita Classica",
                    "description": "San Marzano D.O.P. tomato sauce, fresh buffalo mozzarella, aromatic sweet basil leaves, and cold pressed extra virgin olive oil.",
                    "base_price": Decimal("440.00"),
                    "is_veg": True,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1604382355076-af4b0eb60143?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 16,
                    "variants": [
                        ("10-inch Medium", Decimal("0.00"), True),
                        ("12-inch Large", Decimal("120.00"), False)
                    ]
                },
                {
                    "category": "Handcrafted Pizzas",
                    "name": "Spicy Pepperoni & Hot Honey",
                    "description": "Loaded with crispy cupping pepperoni, fresh mozzarella, red chilli flakes, and drizzled with hot fermented organic honey.",
                    "base_price": Decimal("520.00"),
                    "is_veg": False,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1534308983496-4fabb1a015ee?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 16,
                    "variants": [
                        ("10-inch Medium", Decimal("0.00"), True),
                        ("12-inch Large", Decimal("140.00"), False)
                    ]
                },
                # Appetizers
                {
                    "category": "Appetizers & Starters",
                    "name": "Crispy Truffle Parmesan Fries",
                    "description": "Twice-fried golden russet potato batons tossed in white truffle oil, freshly grated 24-month Parmigiano-Reggiano, and parsley.",
                    "base_price": Decimal("220.00"),
                    "is_veg": True,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1576107232684-1279f3908594?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 10,
                    "variants": [
                        ("Regular Portion", Decimal("0.00"), True),
                        ("Sharing Basket", Decimal("90.00"), False)
                    ]
                },
                # Desserts
                {
                    "category": "Artisan Desserts",
                    "name": "Belgian Molten Berry Lava Cake",
                    "description": "Warm dark Valrhona chocolate cake with an oozing liquid ganache centre, topped with wild berry compote and vanilla bean gelato.",
                    "base_price": Decimal("280.00"),
                    "is_veg": True,
                    "is_bestseller": True,
                    "image_url": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 12,
                    "variants": [
                        ("Standard", Decimal("0.00"), True)
                    ]
                },
                # Beverages
                {
                    "category": "Craft Beverages & Shakes",
                    "name": "Smoked Orange & Rosemary Fizz",
                    "description": "Freshly squeezed Valencia orange juice, botanical tonic, smoked rosemary sprig, and dehydrated citrus wheel.",
                    "base_price": Decimal("190.00"),
                    "is_veg": True,
                    "is_bestseller": False,
                    "image_url": "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?w=600&auto=format&fit=crop&q=80",
                    "prep_time": 6,
                    "variants": [
                        ("Standard Glass", Decimal("0.00"), True)
                    ]
                }
            ]

            for d in dishes_data:
                category_obj = saved_cats[d["category"]]
                item = MenuItem(
                    restaurant_id=rest.id,
                    category_id=category_obj.id,
                    name=d["name"],
                    description=d["description"],
                    base_price=d["base_price"],
                    is_veg=d["is_veg"],
                    is_available=True,
                    is_bestseller=d["is_bestseller"],
                    image_url=d["image_url"],
                    preparation_time_minutes=d["prep_time"]
                )
                db.add(item)
                db.commit()
                db.refresh(item)

                for v_name, v_price, is_def in d["variants"]:
                    var = FoodVariant(
                        menu_item_id=item.id,
                        name=v_name,
                        price_adjustment=v_price,
                        is_default=is_def
                    )
                    db.add(var)

                # Link all addons to this item
                for addon in all_addons:
                    assoc = MenuItemAddon(menu_item_id=item.id, addon_id=addon.id)
                    db.add(assoc)

                db.commit()
            print("✅ Menu categories and dishes populated with rich descriptions, pricing, and variants.")

        # Seed Inventory Items & Recipes
        if db.query(InventoryItem).count() == 0:
            print("🌱 Seeding Inventory Items and Recipes...")
            raw_ingredients = [
                ("Salmon Fillets", "INV-SLM-01", Decimal("18.5"), Decimal("5.0"), "kg", Decimal("1200.00")),
                ("Ramen Broth Base", "INV-RAM-01", Decimal("35.0"), Decimal("8.0"), "l", Decimal("180.00")),
                ("Ramen Hand Noodles", "INV-NOD-01", Decimal("40.0"), Decimal("10.0"), "pcs", Decimal("30.00")),
                ("Brioche Burger Buns", "INV-BUN-01", Decimal("50.0"), Decimal("15.0"), "pcs", Decimal("22.00")),
                ("Smoked Cheddar Cheese", "INV-CHS-01", Decimal("12.0"), Decimal("3.0"), "kg", Decimal("650.00")),
                ("Buffalo Mozzarella", "INV-MOZ-01", Decimal("15.0"), Decimal("4.0"), "kg", Decimal("580.00")),
                ("Truffle Oil", "INV-TRF-01", Decimal("4.5"), Decimal("1.5"), "l", Decimal("2800.00")),
                ("Russet Potatoes", "INV-POT-01", Decimal("60.0"), Decimal("15.0"), "kg", Decimal("40.00")),
                ("Valrhona Chocolate", "INV-CHO-01", Decimal("8.0"), Decimal("2.0"), "kg", Decimal("1400.00")),
                ("Valencia Oranges", "INV-ORG-01", Decimal("25.0"), Decimal("5.0"), "kg", Decimal("90.00")),
            ]
            saved_inv = {}
            for name, sku, stock, min_stk, unit, cost in raw_ingredients:
                inv = InventoryItem(
                    restaurant_id=rest.id,
                    name=name,
                    sku=sku,
                    current_stock=stock,
                    minimum_stock=min_stk,
                    unit=unit,
                    cost_per_unit=cost,
                    last_restocked_at=datetime.utcnow()
                )
                db.add(inv)
                db.commit()
                db.refresh(inv)
                saved_inv[name] = inv

            # Link recipes
            ramen_item = db.query(MenuItem).filter(MenuItem.name.ilike("%Volcano Tonkotsu%")).first()
            if ramen_item:
                db.add(Recipe(menu_item_id=ramen_item.id, inventory_item_id=saved_inv["Ramen Broth Base"].id, quantity_required=Decimal("0.400")))
                db.add(Recipe(menu_item_id=ramen_item.id, inventory_item_id=saved_inv["Ramen Hand Noodles"].id, quantity_required=Decimal("1.000")))

            burger_item = db.query(MenuItem).filter(MenuItem.name.ilike("%Smokey Truffle%")).first()
            if burger_item:
                db.add(Recipe(menu_item_id=burger_item.id, inventory_item_id=saved_inv["Brioche Burger Buns"].id, quantity_required=Decimal("1.000")))
                db.add(Recipe(menu_item_id=burger_item.id, inventory_item_id=saved_inv["Smoked Cheddar Cheese"].id, quantity_required=Decimal("0.050")))

            db.commit()
            print("✅ Inventory and recipe links populated.")

        # Seed Coupons
        if db.query(Coupon).count() == 0:
            print("🌱 Seeding Promotional Coupons...")
            coupons = [
                Coupon(
                    restaurant_id=rest.id,
                    code="WELCOME20",
                    discount_type="percentage",
                    discount_value=Decimal("20.00"),
                    min_order_value=Decimal("400.00"),
                    max_discount=Decimal("150.00"),
                    is_active=True
                ),
                Coupon(
                    restaurant_id=rest.id,
                    code="SMARTDINE",
                    discount_type="flat",
                    discount_value=Decimal("100.00"),
                    min_order_value=Decimal("600.00"),
                    max_discount=Decimal("100.00"),
                    is_active=True
                ),
                Coupon(
                    restaurant_id=rest.id,
                    code="VIP50",
                    discount_type="percentage",
                    discount_value=Decimal("15.00"),
                    min_order_value=Decimal("1000.00"),
                    max_discount=Decimal("300.00"),
                    is_active=True
                )
            ]
            db.add_all(coupons)
            db.commit()
            print("✅ Coupons WELCOME20, SMARTDINE, and VIP50 seeded.")

        # Seed Sample Historical Orders for Chart.js Analytics
        if db.query(Order).count() == 0:
            print("🌱 Seeding Sample Orders and Financial Transactions for Analytics...")
            tables = db.query(RestaurantTable).all()
            menu_items = db.query(MenuItem).all()
            
            # Create orders over the past 5 days
            for days_ago in range(4, -1, -1):
                order_date = datetime.utcnow() - timedelta(days=days_ago, hours=3)
                tbl = tables[days_ago % len(tables)]
                
                # Active session
                sess = TableSession(
                    restaurant_id=rest.id,
                    table_id=tbl.id,
                    status="closed" if days_ago > 0 else "active",
                    started_at=order_date,
                    closed_at=order_date + timedelta(hours=1) if days_ago > 0 else None,
                    total_amount=Decimal("1120.00"),
                    paid_amount=Decimal("1120.00") if days_ago > 0 else Decimal("0.00")
                )
                db.add(sess)
                db.commit()
                db.refresh(sess)

                sample_order = Order(
                    order_number=f"ORD-{order_date.strftime('%Y%m%d')}-{1000 + days_ago}",
                    restaurant_id=rest.id,
                    table_id=tbl.id,
                    session_id=sess.id,
                    customer_name=f"Guest Dining {days_ago + 1}",
                    customer_phone="+91 98123 45678",
                    status=OrderStatus.COMPLETED if days_ago > 0 else OrderStatus.PREPARING,
                    subtotal=Decimal("980.00"),
                    tax_amount=Decimal("49.00"),
                    service_charge=Decimal("24.50"),
                    discount_amount=Decimal("50.00"),
                    tip_amount=Decimal("40.00"),
                    total_amount=Decimal("1043.50"),
                    payment_status=PaymentStatus.PAID if days_ago > 0 else PaymentStatus.UNPAID,
                    estimated_prep_time=20,
                    created_at=order_date
                )
                db.add(sample_order)
                db.commit()
                db.refresh(sample_order)

                # Add items
                for mi in menu_items[:2]:
                    oi = OrderItem(
                        order_id=sample_order.id,
                        menu_item_id=mi.id,
                        item_name=mi.name,
                        unit_price=mi.base_price,
                        quantity=1,
                        subtotal=mi.base_price,
                        spice_level="Medium",
                        status="served" if days_ago > 0 else "preparing",
                        created_at=order_date
                    )
                    db.add(oi)

                if days_ago > 0:
                    pm_methods = ["upi", "card", "cash", "online"]
                    pm = Payment(
                        restaurant_id=rest.id,
                        order_id=sample_order.id,
                        session_id=sess.id,
                        amount=sample_order.total_amount,
                        tip_amount=sample_order.tip_amount,
                        payment_method=pm_methods[days_ago % len(pm_methods)],
                        payment_status="completed",
                        transaction_reference=f"TXN-INIT-{days_ago}",
                        created_at=order_date
                    )
                    db.add(pm)

                # Reviews
                if days_ago in [1, 2, 3]:
                    rev = Review(
                        restaurant_id=rest.id,
                        order_id=sample_order.id,
                        table_id=tbl.id,
                        food_rating=5,
                        service_rating=5 if days_ago != 2 else 4,
                        comment="Exceptional flavors, rapid service, and the QR ordering is super smooth!",
                        customer_name=f"Patron {days_ago}",
                        created_at=order_date
                    )
                    db.add(rev)

            db.commit()
            print("✅ Initial orders, payments, reviews, and analytics data successfully generated.")

        ensure_popular_dishes(db, rest.id)
        print("\n🎉 SMARTDINE SEED COMPLETE! System is fully primed and ready for operation.")
    except Exception as e:
        db.rollback()
        print(f"❌ Error during database seeding: {e}")
        raise e
    finally:
        db.close()


def ensure_popular_dishes(db=None, restaurant_id: int = 1):
    """Idempotently adds popular Indian & comfort dishes if missing."""
    own_db = False
    if db is None:
        db = SessionLocal()
        own_db = True
    try:
        rest = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first() or db.query(Restaurant).first()
        if not rest:
            return
        rid = rest.id

        # Ensure categories exist
        cat_specs = [
            ("Handcrafted Pizzas", "48-hour fermented sourdough fired with oak wood", "pizza", 3),
            ("Gourmet Charcoal Burgers", "Smoked patties, brioche buns, and house sauces", "burger", 2),
            ("Indian Comfort & Street Specials", "Desi ghee khichdi, Mumbai pav bhaji, and classic curries", "utensils", 7),
            ("Artisan Breads & Rotis", "Freshly griddled tawa chapati, butter roti, and tandoori naan", "utensils", 8),
        ]
        cat_map = {}
        for cname, cdesc, cicon, corder in cat_specs:
            cat = db.query(MenuCategory).filter(MenuCategory.restaurant_id == rid, MenuCategory.name == cname).first()
            if not cat:
                cat = MenuCategory(
                    restaurant_id=rid,
                    name=cname,
                    description=cdesc,
                    icon_name=cicon,
                    display_order=corder,
                    is_active=True
                )
                db.add(cat)
                db.commit()
                db.refresh(cat)
            cat_map[cname] = cat

        extra_dishes = [
            {
                "category": "Handcrafted Pizzas",
                "name": "Farmhouse Veg Pizza",
                "description": "Loaded with crisp bell peppers, sweet corn, mushrooms, red onions, and melted mozzarella over tangy San Marzano sauce.",
                "base_price": Decimal("460.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=600&auto=format&fit=crop&q=80",
                "prep_time": 16,
                "variants": [("10-inch Medium", Decimal("0.00"), True), ("12-inch Large", Decimal("130.00"), False)],
            },
            {
                "category": "Gourmet Charcoal Burgers",
                "name": "Classic Crispy Veg Burger",
                "description": "Golden herb-spiced vegetable patty, melted cheddar, crisp iceberg lettuce, tomatoes, and house burger sauce in a toasted brioche bun.",
                "base_price": Decimal("210.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1550547660-d9450f859349?w=600&auto=format&fit=crop&q=80",
                "prep_time": 12,
                "variants": [("Single Patty", Decimal("0.00"), True), ("Double Cheese Patty", Decimal("70.00"), False)],
            },
            {
                "category": "Indian Comfort & Street Specials",
                "name": "Mumbai Special Butter Pav Bhaji",
                "description": "Slow-mashed spiced vegetable bhaji finished with generous Amul butter, served with 2 toasted masala pav, chopped onions, and lemon.",
                "base_price": Decimal("240.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1606491956689-2ea866880c84?w=600&auto=format&fit=crop&q=80",
                "prep_time": 14,
                "variants": [("Regular (2 Pav)", Decimal("0.00"), True), ("Extra Butter + 2 Extra Pav", Decimal("60.00"), False)],
            },
            {
                "category": "Indian Comfort & Street Specials",
                "name": "Desi Ghee Butter Dal Khichdi",
                "description": "Comforting homestyle moong dal and aged basmati rice khichdi tempered with pure desi ghee, jeera, garlic, and served with roasted papad & curd.",
                "base_price": Decimal("260.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=600&auto=format&fit=crop&q=80",
                "prep_time": 15,
                "variants": [("Regular Bowl", Decimal("0.00"), True), ("Tadka Special (Extra Ghee)", Decimal("45.00"), False)],
            },
            {
                "category": "Indian Comfort & Street Specials",
                "name": "Paneer Butter Masala",
                "description": "Soft cottage cheese cubes simmered in rich, velvety tomato-cashew makhani gravy finished with cream and kasuri methi.",
                "base_price": Decimal("360.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1631452180539-96aca7d48617?w=600&auto=format&fit=crop&q=80",
                "prep_time": 16,
                "variants": [("Full Portion", Decimal("0.00"), True)],
            },
            {
                "category": "Artisan Breads & Rotis",
                "name": "Whole Wheat Tawa Chapati (2 Pcs)",
                "description": "Soft, freshly puffed whole-wheat homestyle phulka chapatis cooked on iron tawa.",
                "base_price": Decimal("50.00"),
                "is_veg": True,
                "is_bestseller": False,
                "image_url": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=600&auto=format&fit=crop&q=80",
                "prep_time": 8,
                "variants": [("2 Pieces", Decimal("0.00"), True), ("4 Pieces", Decimal("45.00"), False)],
            },
            {
                "category": "Artisan Breads & Rotis",
                "name": "Butter Tawa Chapati (2 Pcs)",
                "description": "Warm whole-wheat tawa chapatis brushed generously with salted farm butter.",
                "base_price": Decimal("65.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=600&auto=format&fit=crop&q=80",
                "prep_time": 8,
                "variants": [("2 Pieces", Decimal("0.00"), True), ("4 Pieces", Decimal("60.00"), False)],
            },
            {
                "category": "Artisan Breads & Rotis",
                "name": "Butter Garlic Naan",
                "description": "Charcoal tandoor-baked flatbread topped with roasted minced garlic, fresh coriander, and melted butter.",
                "base_price": Decimal("85.00"),
                "is_veg": True,
                "is_bestseller": True,
                "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=600&auto=format&fit=crop&q=80",
                "prep_time": 10,
                "variants": [("1 Piece", Decimal("0.00"), True), ("2 Pieces", Decimal("80.00"), False)],
            },
        ]

        all_addons = db.query(FoodAddon).filter(FoodAddon.restaurant_id == rid).all()
        for d in extra_dishes:
            exists = db.query(MenuItem).filter(MenuItem.restaurant_id == rid, MenuItem.name == d["name"]).first()
            if exists:
                continue
            item = MenuItem(
                restaurant_id=rid,
                category_id=cat_map[d["category"]].id,
                name=d["name"],
                description=d["description"],
                base_price=d["base_price"],
                is_veg=d["is_veg"],
                is_bestseller=d["is_bestseller"],
                is_available=True,
                image_url=d["image_url"],
                preparation_time_minutes=d["prep_time"],
            )
            db.add(item)
            db.commit()
            db.refresh(item)

            for v_name, v_adj, v_def in d["variants"]:
                db.add(FoodVariant(
                    menu_item_id=item.id,
                    name=v_name,
                    price_adjustment=v_adj,
                    is_default=v_def
                ))
            for a in all_addons[:3]:
                db.add(MenuItemAddon(menu_item_id=item.id, addon_id=a.id))
            db.commit()
    finally:
        if own_db:
            db.close()

if __name__ == "__main__":
    seed_database()
