
from flask import session

from app.repositories.product_repository import ProductRepository
from app.services.product_service import ProductService


# ==================================================
# MAISON MUSE - CART SERVICE
# ==================================================


class CartService:

    SESSION_KEY = "cart"
    MAX_QUANTITY = 10
    MAX_CART_ITEMS = 50

    # ==============================================
    # VALIDATE INTEGER INPUT
    # ==============================================

    @staticmethod
    def _parse_integer(value):

        if isinstance(value, bool):
            return None

        if isinstance(value, int):
            return value

        if isinstance(value, str):
            value = value.strip()

            if value.isascii() and value.isdigit():
                try:
                    return int(value)
                except ValueError:
                    return None

        return None

    @classmethod
    def _valid_product_id(cls, value):

        product_id = cls._parse_integer(value)

        if (
            product_id is None
            or not 0 < product_id <= 9223372036854775807
        ):
            return None

        return product_id

    # ==============================================
    # PRICE CONVERSION
    # ==============================================

    @staticmethod
    def _to_rupees(paise):

        if paise % 100 == 0:
            return paise // 100

        return paise / 100

    # ==============================================
    # READ SESSION CART
    # ==============================================

    @classmethod
    def _get_session_cart(cls):

        raw_cart = session.get(cls.SESSION_KEY, {})

        if not isinstance(raw_cart, dict):
            return {}

        cart = {}

        for product_id, quantity in raw_cart.items():

            product_id = cls._valid_product_id(product_id)
            quantity = cls._parse_integer(quantity)

            if (
                product_id is not None
                and quantity is not None
                and 1 <= quantity <= cls.MAX_QUANTITY
            ):
                cart[str(product_id)] = quantity

            if len(cart) >= cls.MAX_CART_ITEMS:
                break

        return cart

    # ==============================================
    # SAVE SESSION CART
    # ==============================================

    @classmethod
    def _save_session_cart(cls, cart):

        session[cls.SESSION_KEY] = cart
        session.modified = True

    # ==============================================
    # STANDARD RESPONSE
    # ==============================================

    @classmethod
    def _response(cls, success, message, cart=None):

        if cart is None:
            cart = cls.get_cart()

        return {
            "success": success,
            "message": message,
            "cart": cart
        }

    # ==============================================
    # GET CART COUNT
    # ==============================================

    @classmethod
    def get_cart_count(cls):

        cart = cls._get_session_cart()

        return sum(cart.values())

    # ==============================================
    # GET COMPLETE CART
    # ==============================================

    @classmethod
    def get_cart(cls):

        cart = cls._get_session_cart()

        product_ids = [
            int(product_id)
            for product_id in cart
        ]

        products = (
            ProductRepository.get_by_ids(product_ids)
            if product_ids
            else []
        )

        product_map = {
            str(product["id"]): product
            for product in products
        }

        items = []
        issues = []

        subtotal_paise = 0
        savings_paise = 0

        for product_id, quantity in cart.items():

            product = product_map.get(product_id)

            # Product deleted or no longer active.

            if product is None:

                issues.append({
                    "product_id": int(product_id),
                    "message": "Product is no longer available."
                })

                items.append({
                    "product_id": int(product_id),
                    "id": int(product_id),
                    "name": "Unavailable product",
                    "slug": None,
                    "quantity": quantity,
                    "price": None,
                    "price_paise": None,
                    "line_total": None,
                    "line_total_paise": None,
                    "image": None,
                    "image_path": None,
                    "stock": 0,
                    "max_quantity": 0,
                    "in_stock": False,
                    "is_available": False,
                    "availability_message":
                        "Product is no longer available."
                })

                continue

            # Always use database prices.

            price_paise = int(product["price_paise"])

            original_price_paise = (
                product.get("original_price_paise")
                or price_paise
            )

            stock = int(product["stock"])

            max_quantity = min(
                max(stock, 0),
                cls.MAX_QUANTITY
            )

            line_total_paise = (
                price_paise * quantity
            )

            line_savings_paise = (
                max(
                    original_price_paise - price_paise,
                    0
                ) * quantity
            )

            is_available = (
                stock > 0
                and quantity <= max_quantity
            )

            availability_message = ""

            if stock <= 0:

                availability_message = (
                    "This product is out of stock."
                )

            elif quantity > max_quantity:

                availability_message = (
                    f"Only {max_quantity} units "
                    "are currently available."
                )

            if not is_available:

                issues.append({
                    "product_id": product["id"],
                    "message": availability_message
                })

            item = {
                "id": product["id"],
                "product_id": product["id"],
                "name": product["name"],
                "slug": product["slug"],

                "category": product.get("category"),
                "category_name":
                    product.get("category_name"),

                "image": product.get("primary_image"),
                "image_path":
                    product.get("primary_image_path"),

                "quantity": quantity,

                "price":
                    cls._to_rupees(price_paise),

                "price_paise": price_paise,

                "original_price":
                    cls._to_rupees(original_price_paise),

                "original_price_paise":
                    original_price_paise,

                "line_total":
                    cls._to_rupees(line_total_paise),

                "line_total_paise":
                    line_total_paise,

                "savings":
                    cls._to_rupees(line_savings_paise),

                "savings_paise":
                    line_savings_paise,

                "stock": stock,
                "max_quantity": max_quantity,

                "in_stock": stock > 0,
                "is_available": is_available,

                "availability_message":
                    availability_message
            }

            items.append(item)

            subtotal_paise += line_total_paise
            savings_paise += line_savings_paise

        total_quantity = sum(cart.values())

        return {
            "items": items,

            "cart_count": total_quantity,
            "total_quantity": total_quantity,
            "unique_items": len(cart),

            "subtotal":
                cls._to_rupees(subtotal_paise),

            "subtotal_paise":
                subtotal_paise,

            "total_savings":
                cls._to_rupees(savings_paise),

            "total_savings_paise":
                savings_paise,

            "currency": "INR",

            "is_empty": not bool(cart),

            "is_valid":
                bool(cart) and not issues,

            "issues": issues
        }

    # ==============================================
    # ADD PRODUCT TO CART
    # ==============================================

    @classmethod
    def add_item(cls, product_id, quantity=1):

        product_id = cls._valid_product_id(product_id)
        quantity = cls._parse_integer(quantity)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        if quantity is None or quantity <= 0:

            return cls._response(
                False,
                "Invalid product quantity."
            )

        cart = cls._get_session_cart()

        key = str(product_id)

        current_quantity = cart.get(key, 0)

        new_quantity = current_quantity + quantity

        if (
            key not in cart
            and len(cart) >= cls.MAX_CART_ITEMS
        ):

            return cls._response(
                False,
                "Your shopping bag is full."
            )

        if new_quantity > cls.MAX_QUANTITY:

            return cls._response(
                False,
                "Maximum 10 units per product are allowed."
            )

        # Reuse existing purchase validation.

        validation = ProductService.validate_purchase(
            product_id=product_id,
            quantity=new_quantity
        )

        if not validation["success"]:

            return cls._response(
                False,
                validation["message"]
            )

        cart[key] = new_quantity

        cls._save_session_cart(cart)

        return cls._response(
            True,
            "Product added to your shopping bag."
        )

    # ==============================================
    # UPDATE PRODUCT QUANTITY
    # ==============================================

    @classmethod
    def update_quantity(cls, product_id, quantity):

        product_id = cls._valid_product_id(product_id)
        quantity = cls._parse_integer(quantity)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        if quantity is None or quantity < 0:

            return cls._response(
                False,
                "Invalid product quantity."
            )

        cart = cls._get_session_cart()

        key = str(product_id)

        if key not in cart:

            return cls._response(
                False,
                "Product is not in your shopping bag."
            )

        # Quantity zero removes the item.

        if quantity == 0:

            return cls.remove_item(product_id)

        if quantity > cls.MAX_QUANTITY:

            return cls._response(
                False,
                "Maximum 10 units per product are allowed."
            )

        validation = ProductService.validate_purchase(
            product_id=product_id,
            quantity=quantity
        )

        if not validation["success"]:

            return cls._response(
                False,
                validation["message"]
            )

        cart[key] = quantity

        cls._save_session_cart(cart)

        return cls._response(
            True,
            "Product quantity updated."
        )

    # ==============================================
    # REMOVE PRODUCT
    # ==============================================

    @classmethod
    def remove_item(cls, product_id):

        product_id = cls._valid_product_id(product_id)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        cart = cls._get_session_cart()

        key = str(product_id)

        if key not in cart:

            return cls._response(
                False,
                "Product is not in your shopping bag."
            )

        cart.pop(key)

        cls._save_session_cart(cart)

        return cls._response(
            True,
            "Product removed from your shopping bag."
        )

    # ==============================================
    # CLEAR CART
    # ==============================================

    @classmethod
    def clear_cart(cls):

        session.pop(cls.SESSION_KEY, None)
        session.modified = True

        return cls._response(
            True,
            "Your shopping bag is now empty."
        )

    # ==============================================
    # VALIDATE CART BEFORE CHECKOUT
    # ==============================================

    @classmethod
    def validate_cart(cls):

        cart = cls.get_cart()

        if cart["is_empty"]:

            return cls._response(
                False,
                "Your shopping bag is empty.",
                cart
            )

        if cart["issues"]:

            return cls._response(
                False,
                "Please resolve unavailable items "
                "before proceeding to checkout.",
                cart
            )

        return cls._response(
            True,
            "Your shopping bag is ready for checkout.",
            cart
        )
