
from app.extensions import fetch_all, fetch_one


# ==================================================
# MAISON MUSE - CATEGORY REPOSITORY
# ==================================================


class CategoryRepository:

    # ==============================================
    # BASE CATEGORY QUERY
    # ==============================================

    BASE_QUERY = """
        SELECT
            c.id,
            c.name,
            c.slug,
            c.description,
            c.image,
            c.banner,
            c.display_order,
            c.is_active,
            c.created_at,
            c.updated_at,
            COUNT(p.id) AS product_count

        FROM categories c

        LEFT JOIN products p
            ON p.category_id = c.id
            AND p.is_active = 1
    """

    # ==============================================
    # FORMAT CATEGORY DATA
    # ==============================================

    @staticmethod
    def _format_category(category):
        """
        Prepare category information for services
        and frontend templates.
        """

        if category is None:
            return None

        category = dict(category)

        category["is_active"] = bool(
            category["is_active"]
        )

        category["product_count"] = int(
            category.get("product_count") or 0
        )

        # Category thumbnail path
        category["image_path"] = (
            f"images/categories/{category['image']}"
            if category.get("image")
            else None
        )

        # Category banner path
        category["banner_path"] = (
            f"images/banners/{category['banner']}"
            if category.get("banner")
            else category["image_path"]
        )

        return category

    # ==============================================
    # GET ALL ACTIVE CATEGORIES
    # ==============================================

    @classmethod
    def get_all(cls, include_inactive=False):
        """
        Retrieve all categories in display order.

        By default, only active categories are returned.
        """

        query = cls.BASE_QUERY

        if not include_inactive:
            query += """
                WHERE c.is_active = 1
            """

        query += """
            GROUP BY c.id
            ORDER BY c.display_order ASC, c.name ASC
        """

        categories = fetch_all(query)

        return [
            cls._format_category(category)
            for category in categories
        ]

    # ==============================================
    # GET CATEGORY BY ID
    # ==============================================

    @classmethod
    def get_by_id(cls, category_id):
        """
        Retrieve an active category by its database ID.
        """

        query = cls.BASE_QUERY + """
            WHERE c.id = ?
                AND c.is_active = 1

            GROUP BY c.id
        """

        category = fetch_one(
            query,
            [category_id]
        )

        return cls._format_category(category)

    # ==============================================
    # GET CATEGORY BY SLUG
    # ==============================================

    @classmethod
    def get_by_slug(cls, slug):
        """
        Retrieve an active category using its
        SEO-friendly URL slug.
        """

        query = cls.BASE_QUERY + """
            WHERE c.slug = ?
                AND c.is_active = 1

            GROUP BY c.id
        """

        category = fetch_one(
            query,
            [slug]
        )

        return cls._format_category(category)

    # ==============================================
    # GET FEATURED CATEGORIES
    # ==============================================

    @classmethod
    def get_featured(cls, limit=5):
        """
        Retrieve categories for the homepage.

        Featured categories are currently determined
        by their configured display order.
        """

        limit = max(0, int(limit))

        query = cls.BASE_QUERY + """
            WHERE c.is_active = 1

            GROUP BY c.id

            ORDER BY
                c.display_order ASC,
                c.name ASC

            LIMIT ?
        """

        categories = fetch_all(
            query,
            [limit]
        )

        return [
            cls._format_category(category)
            for category in categories
        ]

    # ==============================================
    # GET CATEGORIES WITH AVAILABLE PRODUCTS
    # ==============================================

    @classmethod
    def get_available_categories(cls):
        """
        Retrieve active categories containing at least
        one active, in-stock product.
        """

        query = cls.BASE_QUERY + """
            WHERE c.is_active = 1

            AND EXISTS (
                SELECT 1
                FROM products available_product
                WHERE available_product.category_id = c.id
                    AND available_product.is_active = 1
                    AND available_product.stock > 0
            )

            GROUP BY c.id

            ORDER BY
                c.display_order ASC,
                c.name ASC
        """

        categories = fetch_all(query)

        return [
            cls._format_category(category)
            for category in categories
        ]

    # ==============================================
    # CHECK WHETHER CATEGORY EXISTS
    # ==============================================

    @staticmethod
    def exists(slug):
        """
        Check whether an active category exists
        for the supplied slug.
        """

        category = fetch_one(
            """
            SELECT id
            FROM categories
            WHERE slug = ?
                AND is_active = 1
            LIMIT 1
            """,
            [slug]
        )

        return category is not None
