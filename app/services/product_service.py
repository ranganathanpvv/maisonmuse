
from decimal import Decimal, InvalidOperation
from math import ceil

from app.repositories.category_repository import CategoryRepository
from app.repositories.product_repository import ProductRepository


# ==================================================
# MAISON MUSE - PRODUCT SERVICE
# ==================================================


class ProductService:

    # ==============================================
    # APPLICATION CONSTANTS
    # ==============================================

    DEFAULT_PAGE_SIZE = 12

    MAX_PAGE_SIZE = 48

    MAX_SEARCH_LENGTH = 100

    MAX_PRICE = Decimal("10000000")

    DEFAULT_SORT = "default"

    SORT_OPTIONS = {
        "default": "Recommended",
        "newest": "Newest Arrivals",
        "price_asc": "Price: Low to High",
        "price_desc": "Price: High to Low",
        "popularity": "Most Popular",
        "bestsellers": "Bestsellers",
        "name_asc": "Name: A to Z",
        "name_desc": "Name: Z to A"
    }

    # ==============================================
    # INPUT VALIDATION HELPERS
    # ==============================================

    @staticmethod
    def _normalize_text(value):
        """
        Normalize optional text input.
        """

        if value is None:
            return None

        value = str(value).strip()

        return value if value else None

    @staticmethod
    def _normalize_slug(value):
        """
        Normalize category and collection slugs.
        """

        if value is None:
            return None

        value = str(value).strip().lower()

        return value if value else None

    @staticmethod
    def _normalize_integer(value, default=1):
        """
        Safely convert user input to an integer.
        """

        try:

            return int(str(value).strip())

        except (TypeError, ValueError, OverflowError):

            return default

    @classmethod
    def _normalize_price(cls, value):
        """
        Validate price filter input.

        Returns a Decimal amount in rupees.
        Invalid or empty values return None.
        """

        if value is None or str(value).strip() == "":
            return None

        try:

            amount = Decimal(str(value).strip())

            if not amount.is_finite():
                return None

            if amount < 0 or amount > cls.MAX_PRICE:
                return None

            return amount

        except (InvalidOperation, TypeError, ValueError):

            return None

    @staticmethod
    def _normalize_boolean(value):
        """
        Convert URL and form values to booleans.

        Returns:
            True  - enabled
            False - disabled
            None  - unspecified
        """

        if isinstance(value, bool):
            return value

        if value is None:
            return None

        value = str(value).strip().lower()

        if value in ("true", "1", "yes", "on"):
            return True

        if value in ("false", "0", "no", "off"):
            return False

        return None

    @classmethod
    def _normalize_sort(cls, sort):
        """
        Restrict sorting to supported options.
        """

        sort = cls._normalize_text(sort)

        if sort in cls.SORT_OPTIONS:
            return sort

        return cls.DEFAULT_SORT

    @classmethod
    def _normalize_search(cls, search):
        """
        Clean search input and restrict its length.
        """

        search = cls._normalize_text(search)

        if not search:
            return None

        return search[:cls.MAX_SEARCH_LENGTH]

    # ==============================================
    # FILTER VALIDATION
    # ==============================================

    @classmethod
    def normalize_filters(cls, filters=None):
        """
        Prepare validated filters from Flask request
        arguments or a normal Python dictionary.
        """

        filters = filters or {}

        category = cls._normalize_slug(
            filters.get("category")
        )

        collection = cls._normalize_slug(
            filters.get("collection")
        )

        search = cls._normalize_search(
            filters.get("search") or filters.get("q")
        )

        min_price = cls._normalize_price(
            filters.get("min_price")
        )

        max_price = cls._normalize_price(
            filters.get("max_price")
        )

        # Correct reversed price ranges.

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):

            min_price, max_price = max_price, min_price

        # Stock filter.

        in_stock = cls._normalize_boolean(
            filters.get("in_stock")
        )

        # New arrival and bestseller filters.

        new_arrivals = (
            cls._normalize_boolean(
                filters.get("new_arrivals")
            ) is True
        )

        bestsellers = (
            cls._normalize_boolean(
                filters.get("bestsellers")
            ) is True
        )

        # Sorting.

        sort = cls._normalize_sort(
            filters.get("sort")
        )

        # Pagination.

        page = max(
            1,
            cls._normalize_integer(
                filters.get("page"),
                default=1
            )
        )

        per_page = cls._normalize_integer(
            filters.get("per_page"),
            default=cls.DEFAULT_PAGE_SIZE
        )

        per_page = min(
            cls.MAX_PAGE_SIZE,
            max(1, per_page)
        )

        return {
            "category": category,
            "collection": collection,
            "search": search,
            "min_price": min_price,
            "max_price": max_price,
            "in_stock": in_stock,
            "new_arrivals": new_arrivals,
            "bestsellers": bestsellers,
            "sort": sort,
            "page": page,
            "per_page": per_page
        }

    # ==============================================
    # PAGINATION
    # ==============================================

    @staticmethod
    def _build_pagination(total, page, per_page):
        """
        Prepare pagination information for templates.
        """

        total_pages = ceil(total / per_page)

        if total_pages == 0:
            page = 1
        else:
            page = min(page, total_pages)

        offset = (page - 1) * per_page

        start_item = offset + 1 if total else 0

        end_item = min(
            offset + per_page,
            total
        )

        has_previous = page > 1

        has_next = page < total_pages

        page_numbers = list(
            range(
                max(1, page - 2),
                min(total_pages, page + 2) + 1
            )
        )

        return {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "offset": offset,
            "start_item": start_item,
            "end_item": end_item,
            "has_previous": has_previous,
            "has_prev": has_previous,
            "has_next": has_next,
            "previous_page": (
                page - 1 if has_previous else None
            ),
            "next_page": (
                page + 1 if has_next else None
            ),
            "page_numbers": page_numbers
        }

    # ==============================================
    # HOMEPAGE DATA
    # ==============================================

    @classmethod
    def get_homepage_data(cls):
        """
        Prepare dynamic homepage content.

        Existing banners, branding and static
        sections remain controlled by templates.
        """

        categories = CategoryRepository.get_featured(
            limit=5
        )

        bestsellers = ProductRepository.get_bestsellers(
            limit=5
        )

        new_arrivals = ProductRepository.get_new_arrivals(
            limit=8
        )

        korean_edit = ProductRepository.get_by_collection(
            collection_slug="korean-edit",
            limit=4
        )

        featured_products = ProductRepository.get_featured(
            limit=8
        )

        return {
            "categories": categories,
            "bestsellers": bestsellers,
            "new_arrivals": new_arrivals,
            "korean_edit": korean_edit,
            "featured_products": featured_products
        }

    # ==============================================
    # SHOP / PRODUCT LISTING
    # ==============================================

    @classmethod
    def get_listing_data(cls, filters=None):
        """
        Prepare all information required by the
        product listing page.
        """

        filters = cls.normalize_filters(filters)

        # Retrieve categories for filter controls.

        categories = CategoryRepository.get_all()

        # Identify the selected category.

        selected_category = None

        if filters["category"]:

            selected_category = next(
                (
                    category
                    for category in categories
                    if category["slug"] == filters["category"]
                ),
                None
            )

        # Common repository filter arguments.

        query_filters = {
            "category": filters["category"],
            "collection": filters["collection"],
            "search": filters["search"],
            "min_price": filters["min_price"],
            "max_price": filters["max_price"],
            "in_stock": filters["in_stock"],
            "new_arrivals": filters["new_arrivals"],
            "bestsellers": filters["bestsellers"]
        }

        # Count matching products.

        total_products = ProductRepository.count(
            **query_filters
        )

        # Prepare pagination.

        pagination = cls._build_pagination(
            total=total_products,
            page=filters["page"],
            per_page=filters["per_page"]
        )

        filters["page"] = pagination["page"]

        # Retrieve the current page of products.

        if total_products:

            products = ProductRepository.get_all(
                **query_filters,
                sort=filters["sort"],
                limit=pagination["per_page"],
                offset=pagination["offset"]
            )

        else:

            products = []

        # Retrieve the price range for the selected
        # category or collection.

        price_range = ProductRepository.get_price_range(
            category=filters["category"],
            collection=filters["collection"]
        )

        # Determine page heading.

        page_title = "Shop All"

        page_description = (
            "Discover timeless accessories "
            "for every version of you."
        )

        banner_path = None

        if selected_category:

            page_title = selected_category["name"]

            page_description = (
                selected_category["description"]
                or page_description
            )

            banner_path = (
                selected_category["banner_path"]
            )

        elif filters["collection"]:

            page_title = (
                filters["collection"]
                .replace("-", " ")
                .title()
            )

        elif filters["new_arrivals"]:

            page_title = "New Arrivals"

            page_description = (
                "Meet your newest favourites."
            )

            banner_path = (
                "images/banners/new-arrivals.webp"
            )

        elif filters["bestsellers"]:

            page_title = "Bestsellers"

            page_description = (
                "Discover our most-loved pieces."
            )

        # Search heading takes precedence.

        if filters["search"]:

            page_title = (
                f"Search results for "
                f"'{filters['search']}'"
            )

            page_description = (
                f"{total_products} matching "
                f"product{'s' if total_products != 1 else ''}"
            )

            banner_path = None

        # Determine whether filters are applied.

        has_active_filters = any([
            filters["category"],
            filters["collection"],
            filters["search"],
            filters["min_price"] is not None,
            filters["max_price"] is not None,
            filters["in_stock"] is not None,
            filters["new_arrivals"],
            filters["bestsellers"]
        ])

        return {
            "products": products,
            "categories": categories,
            "selected_category": selected_category,
            "filters": filters,
            "sort_options": cls.SORT_OPTIONS.copy(),
            "pagination": pagination,
            "price_range": price_range,
            "total_products": total_products,
            "page_title": page_title,
            "page_description": page_description,
            "banner_path": banner_path,
            "has_active_filters": has_active_filters,
            "has_products": bool(products)
        }

    # ==============================================
    # CATEGORY PAGE
    # ==============================================

    @classmethod
    def get_category_data(
        cls,
        category_slug,
        filters=None
    ):
        """
        Prepare a category-specific shopping page.

        Returns None when the category does not exist.
        """

        category_slug = cls._normalize_slug(
            category_slug
        )

        if not category_slug:
            return None

        category = CategoryRepository.get_by_slug(
            category_slug
        )

        if category is None:
            return None

        filters = dict(filters or {})

        filters["category"] = category_slug

        data = cls.get_listing_data(filters)

        data["category"] = category

        return data

    # ==============================================
    # COLLECTION PAGE
    # ==============================================

    @classmethod
    def get_collection_data(
        cls,
        collection_slug,
        filters=None
    ):
        """
        Prepare a collection-specific shopping page.
        """

        collection_slug = cls._normalize_slug(
            collection_slug
        )

        if not collection_slug:
            return None

        filters = dict(filters or {})

        filters["collection"] = collection_slug

        return cls.get_listing_data(filters)

    # ==============================================
    # PRODUCT DETAILS
    # ==============================================

    @classmethod
    def get_product_details(cls, slug):
        """
        Prepare data for an individual product page.

        Returns None when the product is unavailable
        or does not exist.
        """

        slug = cls._normalize_slug(slug)

        if not slug:
            return None

        product = ProductRepository.get_by_slug(
            slug
        )

        if product is None:
            return None

        category = CategoryRepository.get_by_id(
            product["category_id"]
        )

        related_products = (
            ProductRepository.get_related_products(
                product_id=product["id"],
                limit=4
            )
        )

        # Prepare breadcrumbs.

        breadcrumbs = [
            {
                "label": "Home",
                "type": "home"
            },
            {
                "label": "Shop",
                "type": "shop"
            }
        ]

        if category:

            breadcrumbs.append({
                "label": category["name"],
                "type": "category",
                "slug": category["slug"]
            })

        breadcrumbs.append({
            "label": product["name"],
            "type": "product",
            "slug": product["slug"]
        })

        # Prepare product badges.

        badges = []

        if product["is_new_arrival"]:
            badges.append("New Arrival")

        if product["is_bestseller"]:
            badges.append("Bestseller")

        if product["has_discount"]:

            badges.append(
                f"{product['discount_percentage']}% OFF"
            )

        # Quantity restrictions.

        max_quantity = min(
            product["stock"],
            10
        )

        return {
            "product": product,
            "category": category,
            "related_products": related_products,
            "breadcrumbs": breadcrumbs,
            "badges": badges,
            "max_quantity": max_quantity,
            "can_purchase": product["in_stock"],
            "page_title": product["name"],
            "page_description": (
                product["description"] or ""
            )
        }

    # ==============================================
    # PRODUCT SEARCH
    # ==============================================

    @classmethod
    def search_products(
        cls,
        search_term,
        filters=None
    ):
        """
        Prepare full product search results.
        """

        search_term = cls._normalize_search(
            search_term
        )

        filters = dict(filters or {})

        filters.pop("q", None)

        filters["search"] = search_term

        if not search_term:

            data = cls.get_listing_data(filters)

            data["products"] = []

            data["total_products"] = 0

            data["pagination"] = cls._build_pagination(
                total=0,
                page=1,
                per_page=data["filters"]["per_page"]
            )

            data["filters"]["page"] = 1

            data["has_products"] = False

            data["page_title"] = "Search Products"

            data["page_description"] = (
                "Enter a product name to begin searching."
            )

            data["banner_path"] = None

            return data

        return cls.get_listing_data(filters)

    # ==============================================
    # LIVE SEARCH SUGGESTIONS
    # ==============================================

    @classmethod
    def get_search_suggestions(
        cls,
        search_term,
        limit=6
    ):
        """
        Prepare lightweight search suggestions
        for the header search interface.
        """

        search_term = cls._normalize_search(
            search_term
        )

        if not search_term or len(search_term) < 2:
            return []

        limit = min(
            10,
            max(
                1,
                cls._normalize_integer(
                    limit,
                    default=6
                )
            )
        )

        products = ProductRepository.search(
            search_term=search_term,
            limit=limit
        )

        return [
            {
                "id": product["id"],
                "name": product["name"],
                "slug": product["slug"],
                "price": product["price"],
                "original_price": product["original_price"],
                "category": product["category_name"],
                "image": product["primary_image"],
                "image_path": product["primary_image_path"],
                "in_stock": product["in_stock"]
            }
            for product in products
        ]

    # ==============================================
    # NEW ARRIVALS
    # ==============================================

    @classmethod
    def get_new_arrivals_data(cls, filters=None):

        filters = dict(filters or {})

        filters["new_arrivals"] = True

        if not filters.get("sort"):

            filters["sort"] = "newest"

        return cls.get_listing_data(filters)

    # ==============================================
    # BESTSELLERS
    # ==============================================

    @classmethod
    def get_bestsellers_data(cls, filters=None):

        filters = dict(filters or {})

        filters["bestsellers"] = True

        if not filters.get("sort"):

            filters["sort"] = "bestsellers"

        return cls.get_listing_data(filters)

    # ==============================================
    # WISHLIST PRODUCT RETRIEVAL
    # ==============================================

    @classmethod
    def get_wishlist_products(cls, product_ids):
        """
        Retrieve active products from saved IDs.
        """

        if not product_ids:
            return []

        valid_ids = []

        for product_id in product_ids:

            product_id = cls._normalize_integer(
                product_id,
                default=0
            )

            if 0 < product_id <= 9223372036854775807:

                valid_ids.append(product_id)

        valid_ids = list(
            dict.fromkeys(valid_ids)
        )

        if not valid_ids:
            return []

        return ProductRepository.get_by_ids(
            valid_ids
        )

    # ==============================================
    # VALIDATE PRODUCT PURCHASE
    # ==============================================

    @classmethod
    def validate_purchase(
        cls,
        product_id,
        quantity=1
    ):
        """
        Validate product availability and quantity.

        This does not reserve stock or create orders.
        """

        product_id = cls._normalize_integer(
            product_id,
            default=0
        )

        quantity = cls._normalize_integer(
            quantity,
            default=0
        )

        if not 0 < product_id <= 9223372036854775807:

            return {
                "success": False,
                "message": "Invalid product.",
                "product": None
            }

        if quantity <= 0:

            return {
                "success": False,
                "message": "Invalid product quantity.",
                "product": None
            }

        if quantity > 10:

            return {
                "success": False,
                "message": (
                    "Maximum 10 units per product "
                    "are allowed."
                ),
                "product": None
            }

        product = ProductRepository.get_by_id(
            product_id
        )

        if product is None:

            return {
                "success": False,
                "message": "Product not found.",
                "product": None
            }

        if not product["in_stock"]:

            return {
                "success": False,
                "message": "This product is out of stock.",
                "product": product
            }

        if quantity > product["stock"]:

            return {
                "success": False,
                "message": (
                    f"Only {product['stock']} "
                    "units are available."
                ),
                "product": product
            }

        subtotal_paise = (
            product["price_paise"] * quantity
        )

        subtotal = Decimal(
            subtotal_paise
        ) / Decimal("100")

        return {
            "success": True,
            "message": "Product is available.",
            "product": product,
            "quantity": quantity,
            "subtotal_paise": subtotal_paise,
            "subtotal": subtotal
        }
