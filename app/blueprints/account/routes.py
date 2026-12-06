
from flask import jsonify, render_template, request

from app.blueprints.account import account_bp
from app.services.wishlist_service import WishlistService


# ==================================================
# MAISON MUSE - ACCOUNT BLUEPRINT
# ==================================================


# ==============================================
# STANDARD JSON RESPONSE
# ==============================================

def _json_response(payload, status_code=200):

    response = jsonify(payload)

    response.status_code = status_code

    response.headers["Cache-Control"] = "no-store"

    return response


# ==============================================
# ERROR RESPONSE
# ==============================================

def _error_response(message, status_code=400):

    return _json_response({
        "success": False,
        "message": message
    }, status_code)


# ==============================================
# VALIDATE JSON REQUEST
# ==============================================

def _get_json_payload():

    if not request.is_json:

        return None, _error_response(
            "Content-Type must be application/json.",
            415
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return None, _error_response(
            "Invalid JSON request."
        )

    return data, None


# ==============================================
# HANDLE SERVICE RESPONSE
# ==============================================

def _service_response(result):

    return _json_response(
        result,
        200 if result["success"] else 400
    )


# ==============================================
# EXISTING LOGIN PAGE
# ==============================================

@account_bp.route("/login", methods=["GET"])
def login():

    return render_template(
        "account/login.html"
    )


# ==============================================
# WISHLIST PAGE
# ==============================================

@account_bp.route("/wishlist", methods=["GET"])
def wishlist():

    response = render_template(
        "account/profile.html",
        wishlist=WishlistService.get_wishlist()
    )

    return response, 200, {
        "Cache-Control": "no-store"
    }


# ==============================================
# GET WISHLIST
# ==============================================

@account_bp.route("/wishlist/api", methods=["GET"])
def get_wishlist():

    data = WishlistService.get_wishlist()

    return _json_response({
        "success": True,
        "wishlist_count": data["wishlist_count"],
        "wishlist": data
    })


# ==============================================
# SHARED PRODUCT ACTION HANDLER
# ==============================================

def _product_action(action):

    data, error = _get_json_payload()

    if error is not None:
        return error

    if "product_id" not in data:

        return _error_response(
            "Product ID is required."
        )

    return _service_response(
        action(product_id=data["product_id"])
    )


# ==============================================
# ADD PRODUCT TO WISHLIST
# ==============================================

@account_bp.route(
    "/wishlist/api/add",
    methods=["POST"]
)
def add_wishlist_item():

    return _product_action(
        WishlistService.add_item
    )


# ==============================================
# REMOVE PRODUCT FROM WISHLIST
# ==============================================

@account_bp.route(
    "/wishlist/api/remove",
    methods=["POST"]
)
def remove_wishlist_item():

    return _product_action(
        WishlistService.remove_item
    )


# ==============================================
# TOGGLE WISHLIST STATUS
# ==============================================

@account_bp.route(
    "/wishlist/api/toggle",
    methods=["POST"]
)
def toggle_wishlist_item():

    return _product_action(
        WishlistService.toggle_item
    )


# ==============================================
# CLEAR WISHLIST
# ==============================================

@account_bp.route(
    "/wishlist/api/clear",
    methods=["POST"]
)
def clear_wishlist():

    data, error = _get_json_payload()

    if error is not None:
        return error

    return _service_response(
        WishlistService.clear_wishlist()
    )
