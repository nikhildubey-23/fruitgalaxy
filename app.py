from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json
import hashlib
import os
import functools
from jinja2 import pass_eval_context
from markupsafe import Markup

app = Flask(__name__)
app.secret_key = "fruites_galaxy_super_secret_key_2026"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///galaxy.db"
db = SQLAlchemy(app)

@pass_eval_context
def fromjson_filter(eval_ctx, value):
    return json.loads(value)

app.jinja_env.filters["fromjson"] = fromjson_filter


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, nullable=False, default=0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    image = db.Column(db.String(200), default="default.jpg")
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), default="")
    items = db.Column(db.Text, nullable=False)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


with app.app_context():
    db.create_all()
    if not Admin.query.first():
        admin = Admin(username="admin", password=hashlib.sha256("admin123".encode()).hexdigest())
        db.session.add(admin)
        db.session.commit()

    if not Product.query.first():
        default_products = [
            Product(name="Red Apple", category="fruit", price=120, cost_price=80, stock=50, image="🍎", description="Fresh juicy red apples from Kashmir"),
            Product(name="Banana", category="fruit", price=60, cost_price=35, stock=80, image="🍌", description="Organic bananas from Kerala"),
            Product(name="Orange", category="fruit", price=100, cost_price=60, stock=60, image="🍊", description="Sweet nagpur oranges"),
            Product(name="Strawberry", category="fruit", price=250, cost_price=150, stock=30, image="🍓", description="Fresh farm strawberries"),
            Product(name="Mango", category="fruit", price=200, cost_price=120, stock=40, image="🥭", description="Alphonso mangoes - king of fruits"),
            Product(name="Grapes", category="fruit", price=150, cost_price=90, stock=45, image="🍇", description="Green seedless grapes"),
            Product(name="Pomegranate", category="fruit", price=180, cost_price=110, stock=35, image="🍑", description="Sweet red pomegranate"),
            Product(name="Blueberry", category="fruit", price=300, cost_price=180, stock=25, image="🫐", description="Fresh blueberries imported"),
            Product(name="Chocolate Cake", category="bakery", price=500, cost_price=300, stock=15, image="🎂", description="Rich Belgian chocolate cake"),
            Product(name="Croissant", category="bakery", price=80, cost_price=40, stock=40, image="🥐", description="Buttery flaky croissants"),
            Product(name="Bread Loaf", category="bakery", price=60, cost_price=30, stock=50, image="🍞", description="Freshly baked whole wheat bread"),
            Product(name="Cupcake", category="bakery", price=100, cost_price=50, stock=35, image="🧁", description="Vanilla cupcakes with cream"),
            Product(name="Donut", category="bakery", price=70, cost_price=35, stock=45, image="🍩", description="Glazed donuts fresh daily"),
            Product(name="Cookie Jar", category="bakery", price=200, cost_price=100, stock=20, image="🍪", description="Assorted chocolate chip cookies"),
            Product(name="Fruit Tart", category="bakery", price=350, cost_price=200, stock=15, image="🥧", description="Fresh fruit custard tart"),
        ]
        db.session.add_all(default_products)
        db.session.commit()


@app.route("/")
def index():
    products = Product.query.all()
    fruits = Product.query.filter_by(category="fruit").limit(4).all()
    bakeries = Product.query.filter_by(category="bakery").limit(4).all()
    return render_template("index.html", fruits=fruits, bakeries=bakeries)


@app.route("/products")
def products():
    category = request.args.get("category", "all")
    if category == "fruit":
        products = Product.query.filter_by(category="fruit").all()
    elif category == "bakery":
        products = Product.query.filter_by(category="bakery").all()
    else:
        products = Product.query.all()
    return render_template("products.html", products=products, category=category)


@app.route("/product/<int:id>")
def product_detail(id):
    product = Product.query.get_or_404(id)
    related = Product.query.filter_by(category=product.category).limit(4).all()
    return render_template("product_detail.html", product=product, related=related)


@app.route("/order", methods=["POST"])
def place_order():
    data = request.get_json()
    items = data.get("items", [])
    customer_name = data.get("customer_name", "")
    customer_phone = data.get("customer_phone", "")

    if not items or not customer_name:
        return jsonify({"success": False, "message": "Please fill all required fields"}), 400

    total = 0
    items_with_prices = []
    for item in items:
        product = Product.query.get(item["id"])
        if product and product.stock >= item["quantity"]:
            subtotal = product.price * item["quantity"]
            total += subtotal
            product.stock -= item["quantity"]
            items_with_prices.append({"name": product.name, "price": product.price, "quantity": item["quantity"], "subtotal": subtotal})
        else:
            return jsonify({"success": False, "message": f"Not enough stock for {product.name if product else 'item'}"}), 400

    order = Order(
        customer_name=customer_name,
        customer_phone=customer_phone,
        items=json.dumps(items_with_prices),
        total=total,
        status="pending"
    )
    db.session.add(order)
    db.session.commit()

    return jsonify({"success": True, "message": "Order placed successfully! Thank you for shopping with Fruits Galaxy."})


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = hashlib.sha256(request.form.get("password", "").encode()).hexdigest()
        admin = Admin.query.filter_by(username=username, password=password).first()
        if admin:
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        return render_template("admin/login.html", error="Invalid credentials")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


def admin_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/admin")
def admin_dashboard():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    total_products = Product.query.count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status="pending").count()
    total_revenue = db.session.query(db.func.sum(Order.total)).scalar() or 0

    products = Product.query.all()
    total_investment = sum(p.cost_price * p.stock for p in products)
    total_profit = total_revenue - total_investment

    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()

    return render_template("admin/dashboard.html",
                         total_products=total_products,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         total_revenue=total_revenue,
                         total_investment=total_investment,
                         total_profit=total_profit,
                         recent_orders=recent_orders)


@app.route("/admin/orders")
def admin_orders():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=orders)


@app.route("/admin/orders/<int:id>/status", methods=["POST"])
def update_order_status(id):
    if not session.get("admin"):
        return jsonify({"success": False}), 401
    order = Order.query.get_or_404(id)
    status = request.get_json().get("status", "")
    if status in ["pending", "confirmed", "completed", "cancelled"]:
        order.status = status
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Invalid status"}), 400


@app.route("/admin/stock")
def admin_stock():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    products = Product.query.all()
    return render_template("admin/stock.html", products=products)


@app.route("/admin/stock/<int:id>", methods=["POST"])
def update_stock(id):
    if not session.get("admin"):
        return jsonify({"success": False}), 401
    product = Product.query.get_or_404(id)
    data = request.get_json()
    product.stock = data.get("stock", product.stock)
    product.price = data.get("price", product.price)
    product.cost_price = data.get("cost_price", product.cost_price)
    db.session.commit()
    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True)
