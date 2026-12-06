
from decimal import Decimal, ROUND_HALF_UP

from app.extensions import fetch_all, fetch_one


# ==================================================
# MAISON MUSE - PRODUCT REPOSITORY
# ==================================================


class ProductRepository:

    # ==============================================
    # BASE PRODUCT QUERY
    # ==============================================

    BASE_QUERY = """
        SELECT
            p.id,
            p.sku,
            p.name,
            p.slug,
            p.category_id,
            p.collection_id,
            p.price,
            p.original_price,
            p.description,
            p.material,
            p.care_instructions,
            p.stock,
            p.is_active,
            p.is_new_arrival,
            p.is_bestseller,
            p.created_at,
            p.updated_at,

            c.name AS category_name,
            c.slug AS category_slug,

            cl.name AS collection_name,
            cl.slug AS collection_slug

        FROM products p

        INNER JOIN categories c
            ON p.category_id = c.id

        LEFT JOIN collections cl
            ON p.collection_id = cl.id

        WHERE p.is_active = 1
            AND c.is_active = 1
    """

    # ==============================================
    # ALLOWED SORTING OPTIONS
    # ==============================================

    SORT_OPTIONS = {
        "default": "p.is_bestseller DESC, p.id ASC",
        "newest": (
            "p.is_new_arrival DESC, "
            "p.created_at DESC, p.id DESC"
        ),
        "price_asc": "p.price ASC, p.id ASC",
        "price_desc": "p.price DESC, p.id ASC",
        "popularity": "p.is_bestseller DESC, p.id ASC",
        "bestsellers": "p.is_bestseller DESC, p.id ASC",
        "name_asc": "p.name ASC, p.id ASC",
        "name_desc": "p.name DESC, p.id ASC"
    }

    # ==============================================
    # PRICE CONVERSION
    # ==============================================

    @staticmethod
    def _to_rupees(paise):
        """
        Convert database prices from paise to rupees.

        Example:
            29900 -> 299
            29950 -> 299.50
        """

        if paise is None:
            return None

        paise = int(paise)

        if paise % 100 == 0:
            return paise // 100

        return paise / 100

    @staticmethod
    def _to_paise(rupees):
        """
        Convert rupees to integer paise for
        database price filtering.
        """

        amount = Decimal(str(rupees))

        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid price amount.")

        return int(
            (amount * 100).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP
            )
        )

    # ==============================================
    # GET PRODUCT IMAGES
    # ==============================================

    @staticmethod
    def get_product_images(product_id):
        """
        Retrieve all images for a product.

        Primary image is returned first, followed
        by the remaining images in display order.
        """

        query = """
            SELECT
                id,
                product_id,
                image_path,
                alt_text,
                display_order,
                is_primary

            FROM product_images

            WHERE product_id = ?

            ORDER BY
                is_primary DESC,
                display_order ASC,
                id ASC
        """

        images = fetch_all(
            query,
            [product_id]
        )

        return [
            {
                **image,
                "is_primary": bool(image["is_primary"]),
                "static_path": (
                    f"images/products/{image['image_path']}"
                )
            }
            for image in images
        ]

    # ==============================================
    # BULK PRODUCT IMAGE RETRIEVAL
    # ==============================================

    @staticmethod
    def _get_images_for_products(product_ids):
        """
        Retrieve images for multiple products.

        Avoids executing a separate image query
        for every product in the catalogue.
        """

        if not product_ids:
            return {}

        image_map = {
            product_id: []
            for product_id in product_ids
        }

        # Process IDs in batches to avoid exceeding
        # database query parameter limits.

        batch_size = 100

        for start in range(
            0,
            len(product_ids),
            batch_size
        ):

            batch_ids = product_ids[
                start:start + batch_size
            ]

            placeholders = ", ".join(
                ["?"] * len(batch_ids)
            )

            query = f"""
                SELECT
                    id,
                    product_id,
                    image_path,
                    alt_text,
                    display_order,
                    is_primary

                FROM product_images

                WHERE product_id IN ({placeholders})

                ORDER BY
                    product_id ASC,
                    is_primary DESC,
                    display_order ASC,
                    id ASC
            """

            images = fetch_all(
                query,
                batch_ids
            )

            for image in images:

                image["is_primary"] = bool(
                    image["is_primary"]
                )

                image["static_path"] = (
                    f"images/products/{image['image_path']}"
                )

                image_map[
                    image["product_id"]
                ].append(image)

        return image_map

    # ==============================================
    # FORMAT PRODUCT DATA
    # ==============================================

    @classmethod
    def _format_product(cls, product, images=None):
        """
        Convert database records into a consistent
        product structure for services and templates.
        """

        if product is None:
            return None

        product = dict(product)

        # Preserve exact database prices in paise.

        product["price_paise"] = product["price"]

        product["original_price_paise"] = (
            product["original_price"]
        )

        # Convert prices for frontend display.

        product["price"] = cls._to_rupees(
            product["price_paise"]
        )

        product["original_price"] = cls._to_rupees(
            product["original_price_paise"]
        )

        # Convert database flags to Python booleans.

        product["is_active"] = bool(
            product["is_active"]
        )

        product["is_new_arrival"] = bool(
            product["is_new_arrival"]
        )

        product["is_bestseller"] = bool(
            product["is_bestseller"]
        )

        # Category and collection aliases.

        product["category"] = product["category_slug"]

        product["collection"] = (
            product["collection_slug"]
        )

        # Stock availability.

        product["stock"] = int(
            product["stock"] or 0
        )

        product["in_stock"] = (
            product["stock"] > 0
        )

        product["stock_status"] = (
            "In Stock"
            if product["in_stock"]
            else "Out of Stock"
        )

        # Discount calculation.

        product["discount_percentage"] = 0

        product["discount_amount"] = 0

        product["has_discount"] = False

        price = product["price_paise"]

        original_price = product["original_price_paise"]

        if original_price and original_price > price:

            discount = original_price - price

            product["discount_percentage"] = round(
                (discount / original_price) * 100
            )

            product["discount_amount"] = (
                cls._to_rupees(discount)
            )

            product["has_discount"] = True

        # Product image information.

        if images is None:

            images = cls.get_product_images(
                product["id"]
            )

        product["image_details"] = images

        # Preserve existing template compatibility.
        # Existing templates expect image filenames.

        product["images"] = [
            image["image_path"]
            for image in images
        ]

        product["image_paths"] = [
            image["static_path"]
            for image in images
        ]

        # Primary image.

        product["primary_image"] = (
            product["images"][0]
            if product["images"]
            else None
        )

        product["primary_image_path"] = (
            product["image_paths"][0]
            if product["image_paths"]
            else None
        )

        # Secondary image for hover effects.

        product["secondary_image"] = (
            product["images"][1]
            if len(product["images"]) > 1
            else None
        )

        product["secondary_image_path"] = (
            product["image_paths"][1]
            if len(product["image_paths"]) > 1
            else None
        )

        return product

    # ==============================================
    # FORMAT MULTIPLE PRODUCTS
    # ==============================================

    @classmethod
    def _format_products(cls, products):
        """
        Format multiple products and retrieve their
        images using bulk queries.
        """

        if not products:
            return []

        product_ids = [
            product["id"]
            for product in products
        ]

        image_map = cls._get_images_for_products(
            product_ids
        )

        return [
            cls._format_product(
                product,
                image_map.get(product["id"], [])
            )
            for product in products
        ]

    # ==============================================
    # BUILD PRODUCT FILTERS
    # ==============================================

    @classmethod
    def _build_filters(
        cls,
        category=None,
        collection=None,
        search=None,
        min_price=None,
        max_price=None,
        in_stock=None,
        new_arrivals=False,
        bestsellers=False
    ):
        """
        Build reusable SQL filter conditions.

        All user-supplied values are passed as
        query parameters.
        """

        conditions = []

        params = []

        # Category filter.

        if category:

            conditions.append(
                "c.slug = ?"
            )

            params.append(category)

        # Collection filter.

        if collection:

            conditions.append(
                "cl.slug = ? AND cl.is_active = 1"
            )

            params.append(collection)

        # Search filter.

        if search and str(search).strip():

            search_term = str(search).strip()

            search_term = (
                search_term
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )

            search_value = f"%{search_term}%"

            conditions.append(
                """
                (
                    p.name LIKE ? ESCAPE '\\'
                    OR p.description LIKE ? ESCAPE '\\'
                    OR p.sku LIKE ? ESCAPE '\\'
                    OR c.name LIKE ? ESCAPE '\\'
                )
                """
            )

            params.extend(
                [search_value] * 4
            )

        # Minimum price.

        if min_price is not None:

            conditions.append(
                "p.price >= ?"
            )

            params.append(
                cls._to_paise(min_price)
            )

        # Maximum price.

        if max_price is not None:

            conditions.append(
                "p.price <= ?"
            )

            params.append(
                cls._to_paise(max_price)
            )

        # Stock availability.

        if in_stock is True:

            conditions.append(
                "p.stock > 0"
            )

        elif in_stock is False:

            conditions.append(
                "p.stock = 0"
            )

        # New arrivals.

        if new_arrivals:

            conditions.append(
                "p.is_new_arrival = 1"
            )

        # Bestsellers.

        if bestsellers:

            conditions.append(
                "p.is_bestseller = 1"
            )

        filter_sql = ""

        if conditions:

            filter_sql = (
                " AND " + " AND ".join(conditions)
            )

        return filter_sql, params

    # ==============================================
    # GET ALL PRODUCTS
    # ==============================================

    @classmethod
    def get_all(
        cls,
        category=None,
        collection=None,
        search=None,
        min_price=None,
        max_price=None,
        in_stock=None,
        new_arrivals=False,
        bestsellers=False,
        sort="default",
        limit=None,
        offset=0
    ):
        """
        Retrieve products with optional filtering,
        sorting and pagination.
        """

        filter_sql, params = cls._build_filters(
            category=category,
            collection=collection,
            search=search,
            min_price=min_price,
            max_price=max_price,
            in_stock=in_stock,
            new_arrivals=new_arrivals,
            bestsellers=bestsellers
        )

        query = cls.BASE_QUERY + filter_sql

        # Only predefined SQL sorting expressions
        # are permitted.

        order_by = cls.SORT_OPTIONS.get(
            sort,
            cls.SORT_OPTIONS["default"]
        )

        query += f" ORDER BY {order_by}"

        offset = max(0, int(offset))

        # Pagination.

        if limit is not None:

            limit = max(0, int(limit))

            query += " LIMIT ? OFFSET ?"

            params.extend(
                [limit, offset]
            )

        elif offset > 0:

            query += " LIMIT -1 OFFSET ?"

            params.append(offset)

        products = fetch_all(
            query,
            params
        )

        return cls._format_products(products)

    # ==============================================
    # GET PRODUCT BY ID
    # ==============================================

    @classmethod
    def get_by_id(cls, product_id):
        """
        Retrieve an active product by ID.
        """

        query = cls.BASE_QUERY + """
            AND p.id = ?
            LIMIT 1
        """

        product = fetch_one(
            query,
            [product_id]
        )

        return cls._format_product(product)

    # ==============================================
    # GET PRODUCT BY SLUG
    # ==============================================

    @classmethod
    def get_by_slug(cls, slug):
        """
        Retrieve an active product by its
        SEO-friendly URL slug.
        """

        query = cls.BASE_QUERY + """
            AND p.slug = ?
            LIMIT 1
        """

        product = fetch_one(
            query,
            [slug]
        )

        return cls._format_product(product)

    # ==============================================
    # GET PRODUCT BY SKU
    # ==============================================

    @classmethod
    def get_by_sku(cls, sku):
        """
        Retrieve an active product by SKU.
        """

        query = cls.BASE_QUERY + """
            AND p.sku = ?
            LIMIT 1
        """

        product = fetch_one(
            query,
            [sku]
        )

        return cls._format_product(product)

    # ==============================================
    # GET PRODUCTS BY MULTIPLE IDS
    # ==============================================

    @classmethod
    def get_by_ids(cls, product_ids):
        """
        Retrieve multiple products by ID.

        Useful for wishlist and shopping cart.
        """

        if not product_ids:
            return []

        product_ids = list(
            dict.fromkeys(
                int(product_id)
                for product_id in product_ids
            )
        )

        products = []

        batch_size = 100

        for start in range(
            0,
            len(product_ids),
            batch_size
        ):

            batch_ids = product_ids[
                start:start + batch_size
            ]

            placeholders = ", ".join(
                ["?"] * len(batch_ids)
            )

            query = cls.BASE_QUERY + f"""
                AND p.id IN ({placeholders})
            """

            products.extend(
                fetch_all(query, batch_ids)
            )

        product_map = {
            product["id"]: product
            for product in products
        }

        ordered_products = [
            product_map[product_id]
            for product_id in product_ids
            if product_id in product_map
        ]

        return cls._format_products(
            ordered_products
        )

    # ==============================================
    # GET PRODUCTS BY CATEGORY
    # ==============================================

    @classmethod
    def get_by_category(
        cls,
        category_slug,
        sort="default",
        limit=None,
        offset=0
    ):

        return cls.get_all(
            category=category_slug,
            sort=sort,
            limit=limit,
            offset=offset
        )

    # ==============================================
    # GET PRODUCTS BY COLLECTION
    # ==============================================

    @classmethod
    def get_by_collection(
        cls,
        collection_slug,
        sort="default",
        limit=None,
        offset=0
    ):

        return cls.get_all(
            collection=collection_slug,
            sort=sort,
            limit=limit,
            offset=offset
        )

    # ==============================================
    # GET NEW ARRIVALS
    # ==============================================

    @classmethod
    def get_new_arrivals(cls, limit=8):

        return cls.get_all(
            new_arrivals=True,
            sort="newest",
            limit=limit
        )

    # ==============================================
    # GET BESTSELLERS
    # ==============================================

    @classmethod
    def get_bestsellers(cls, limit=8):

        return cls.get_all(
            bestsellers=True,
            sort="bestsellers",
            limit=limit
        )

    # ==============================================
    # GET FEATURED PRODUCTS
    # ==============================================

    @classmethod
    def get_featured(cls, limit=8):
        """
        Prioritize bestsellers and available stock.
        """

        return cls.get_all(
            in_stock=True,
            sort="bestsellers",
            limit=limit
        )

    # ==============================================
    # SEARCH PRODUCTS
    # ==============================================

    @classmethod
    def search(
        cls,
        search_term,
        sort="default",
        limit=None,
        offset=0
    ):

        if not search_term or not str(search_term).strip():
            return []

        return cls.get_all(
            search=search_term,
            sort=sort,
            limit=limit,
            offset=offset
        )

    # ==============================================
    # GET RELATED PRODUCTS
    # ==============================================

    @classmethod
    def get_related_products(
        cls,
        product_id,
        limit=4
    ):
        """
        Retrieve other active products from the
        same category, excluding the current product.
        """

        product = cls.get_by_id(product_id)

        if product is None:
            return []

        query = cls.BASE_QUERY + """
            AND p.category_id = ?
            AND p.id != ?
            AND p.stock > 0

            ORDER BY
                p.is_bestseller DESC,
                p.is_new_arrival DESC,
                p.id ASC

            LIMIT ?
        """

        products = fetch_all(
            query,
            [
                product["category_id"],
                product_id,
                max(0, int(limit))
            ]
        )

        return cls._format_products(products)

    # ==============================================
    # COUNT PRODUCTS
    # ==============================================

    @classmethod
    def count(
        cls,
        category=None,
        collection=None,
        search=None,
        min_price=None,
        max_price=None,
        in_stock=None,
        new_arrivals=False,
        bestsellers=False
    ):
        """
        Count products matching the supplied filters.

        Used for catalogue totals and pagination.
        """

        query = """
            SELECT COUNT(p.id) AS total

            FROM products p

            INNER JOIN categories c
                ON p.category_id = c.id

            LEFT JOIN collections cl
                ON p.collection_id = cl.id

            WHERE p.is_active = 1
                AND c.is_active = 1
        """

        filter_sql, params = cls._build_filters(
            category=category,
            collection=collection,
            search=search,
            min_price=min_price,
            max_price=max_price,
            in_stock=in_stock,
            new_arrivals=new_arrivals,
            bestsellers=bestsellers
        )

        query += filter_sql

        result = fetch_one(
            query,
            params
        )

        return int(
            result["total"]
            if result
            else 0
        )

    # ==============================================
    # GET PRODUCT PRICE RANGE
    # ==============================================

    @classmethod
    def get_price_range(
        cls,
        category=None,
        collection=None
    ):
        """
        Retrieve minimum and maximum product prices.

        Useful for the catalogue price filter.
        """

        query = """
            SELECT
                MIN(p.price) AS min_price,
                MAX(p.price) AS max_price

            FROM products p

            INNER JOIN categories c
                ON p.category_id = c.id

            LEFT JOIN collections cl
                ON p.collection_id = cl.id

            WHERE p.is_active = 1
                AND c.is_active = 1
        """

        filter_sql, params = cls._build_filters(
            category=category,
            collection=collection
        )

        query += filter_sql

        result = fetch_one(
            query,
            params
        )

        if not result:
            return {
                "min_price": 0,
                "max_price": 0
            }

        return {
            "min_price": cls._to_rupees(
                result["min_price"] or 0
            ),
            "max_price": cls._to_rupees(
                result["max_price"] or 0
            )
        }

    # ==============================================
    # CHECK PRODUCT AVAILABILITY
    # ==============================================

    @classmethod
    def is_available(cls, product_id, quantity=1):
        """
        Check whether sufficient stock is available.
        """

        quantity = int(quantity)

        if quantity <= 0:
            return False

        query = cls.BASE_QUERY + """
            AND p.id = ?
            AND p.stock >= ?
            LIMIT 1
        """

        product = fetch_one(
            query,
            [product_id, quantity]
        )

        return product is not None
