
from flask import session

from app.repositories.product_repository import ProductRepository


# ==================================================
# MAISON MUSE - WISHLIST SERVICE
# ==================================================


class WishlistService:

    SESSION_KEY = "wishlist"
    MAX_WISHLIST_ITEMS = 50

    # ==============================================
    # VALIDATE PRODUCT ID
    # ==============================================

    @staticmethod
    def _valid_product_id(value):

        if isinstance(value, bool):
            return None

        if isinstance(value, str):

            value = value.strip()

            if not value.isascii() or not value.isdigit():
                return None

            try:
                value = int(value)
            except ValueError:
                return None

        if not isinstance(value, int):
            return None

        if not 0 < value <= 9223372036854775807:
            return None

        return value

    # ==============================================
    # READ SESSION WISHLIST
    # ==============================================

    @classmethod
    def _get_session_wishlist(cls):

        raw_wishlist = session.get(
            cls.SESSION_KEY,
            []
        )

        if not isinstance(raw_wishlist, list):
            return []

        wishlist = []
        seen = set()

        for value in raw_wishlist:

            product_id = cls._valid_product_id(value)

            if product_id is None:
                continue

            if product_id in seen:
                continue

            wishlist.append(product_id)
            seen.add(product_id)

            if len(wishlist) >= cls.MAX_WISHLIST_ITEMS:
                break

        return wishlist

    # ==============================================
    # SAVE SESSION WISHLIST
    # ==============================================

    @classmethod
    def _save_session_wishlist(cls, wishlist):

        session[cls.SESSION_KEY] = wishlist
        session.modified = True

    # ==============================================
    # STANDARD RESPONSE
    # ==============================================

    @classmethod
    def _response(
        cls,
        success,
        message,
        product_id=None
    ):

        wishlist = cls.get_wishlist()

        return {
            "success": success,
            "message": message,
            "product_id": product_id,

            "is_wishlisted": (
                product_id in wishlist["product_ids"]
                if product_id is not None
                else False
            ),

            "wishlist_count":
                wishlist["wishlist_count"],

            "wishlist": wishlist
        }

    # ==============================================
    # GET COMPLETE WISHLIST
    # ==============================================

    @classmethod
    def get_wishlist(cls):

        product_ids = cls._get_session_wishlist()

        products = (
            ProductRepository.get_by_ids(product_ids)
            if product_ids
            else []
        )

        product_map = {
            product["id"]: product
            for product in products
        }

        items = []
        valid_ids = []

        for product_id in product_ids:

            product = product_map.get(product_id)

            # Ignore deleted or inactive products.

            if product is None:
                continue

            # Preserve existing product card compatibility.

            item = dict(product)

            item["product_id"] = product_id
            item["is_wishlisted"] = True

            item["image"] = product.get(
                "primary_image"
            )

            item["image_path"] = product.get(
                "primary_image_path"
            )

            item["can_add_to_cart"] = bool(
                product.get("in_stock", False)
            )

            items.append(item)
            valid_ids.append(product_id)

        # Remove products that are no longer active.

        if valid_ids != product_ids:

            cls._save_session_wishlist(valid_ids)

        return {
            "items": items,
            "product_ids": valid_ids,

            "wishlist_count": len(items),

            "total_items": len(items),

            "available_count": sum(
                1 for item in items
                if item["in_stock"]
            ),

            "out_of_stock_count": sum(
                1 for item in items
                if not item["in_stock"]
            ),

            "is_empty": not bool(items),

            "currency": "INR"
        }

    # ==============================================
    # GET WISHLIST PRODUCT IDS
    # ==============================================

    @classmethod
    def get_wishlist_ids(cls):

        return cls.get_wishlist()["product_ids"]

    # ==============================================
    # GET WISHLIST COUNT
    # ==============================================

    @classmethod
    def get_wishlist_count(cls):

        return cls.get_wishlist()["wishlist_count"]

    # ==============================================
    # CHECK IF PRODUCT IS WISHLISTED
    # ==============================================

    @classmethod
    def is_wishlisted(cls, product_id):

        product_id = cls._valid_product_id(product_id)

        if product_id is None:
            return False

        return product_id in cls.get_wishlist_ids()

    # ==============================================
    # ADD PRODUCT TO WISHLIST
    # ==============================================

    @classmethod
    def add_item(cls, product_id):

        product_id = cls._valid_product_id(product_id)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        # Validate against the latest database records.

        product = ProductRepository.get_by_id(
            product_id
        )

        if product is None:

            return cls._response(
                False,
                "This product is no longer available.",
                product_id
            )

        wishlist = cls.get_wishlist_ids()

        # Adding an existing product is safe.
        # Do not create duplicate wishlist entries.

        if product_id in wishlist:

            return cls._response(
                True,
                "Product is already in your wishlist.",
                product_id
            )

        if len(wishlist) >= cls.MAX_WISHLIST_ITEMS:

            return cls._response(
                False,
                "Your wishlist is full.",
                product_id
            )

        # Most recently saved products appear first.

        wishlist.insert(0, product_id)

        cls._save_session_wishlist(wishlist)

        return cls._response(
            True,
            "Added to your wishlist.",
            product_id
        )

    # ==============================================
    # REMOVE PRODUCT FROM WISHLIST
    # ==============================================

    @classmethod
    def remove_item(cls, product_id):

        product_id = cls._valid_product_id(product_id)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        wishlist = cls._get_session_wishlist()

        if product_id not in wishlist:

            return cls._response(
                True,
                "Product is not in your wishlist.",
                product_id
            )

        wishlist.remove(product_id)

        cls._save_session_wishlist(wishlist)

        return cls._response(
            True,
            "Removed from your wishlist.",
            product_id
        )

    # ==============================================
    # TOGGLE PRODUCT WISHLIST STATUS
    # ==============================================

    @classmethod
    def toggle_item(cls, product_id):

        product_id = cls._valid_product_id(product_id)

        if product_id is None:

            return cls._response(
                False,
                "Invalid product."
            )

        if product_id in cls._get_session_wishlist():

            return cls.remove_item(product_id)

        return cls.add_item(product_id)

    # ==============================================
    # CLEAR WISHLIST
    # ==============================================

    @classmethod
    def clear_wishlist(cls):

        session.pop(cls.SESSION_KEY, None)
        session.modified = True

        return cls._response(
            True,
            "Your wishlist is now empty."
        )
