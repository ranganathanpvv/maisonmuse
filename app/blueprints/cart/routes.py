
from flask import jsonify, render_template, request

from app.blueprints.cart import cart_bp
from app.services.cart_service import CartService


# ==================================================
# MAISON MUSE - CART BLUEPRINT
# ==================================================


# ==============================================
# STANDARD API RESPONSE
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
# HANDLE CART SERVICE RESPONSE
# ==============================================

def _service_response(result):

    status_code = (
        200 if result["success"] else 400
    )

    return _json_response(
        result,
        status_code
    )


# ==============================================
# SHOPPING CART PAGE
# ==============================================

@cart_bp.route("/", methods=["GET"])
def index():

    cart = CartService.get_cart()

    return render_template(
        "cart/index.html",
        cart=cart
    )


# ==============================================
# GET CART
# ==============================================

@cart_bp.route("/api", methods=["GET"])
def get_cart():

    cart = CartService.get_cart()

    return _json_response({
        "success": True,
        "cart": cart
    })


# ==============================================
# ADD PRODUCT TO CART
# ==============================================

@cart_bp.route("/api/add", methods=["POST"])
def add_item():

    data, error = _get_json_payload()

    if error is not None:
        return error

    if "product_id" not in data:

        return _error_response(
            "Product ID is required."
        )

    product_id = data["product_id"]

    quantity = data.get("quantity", 1)

    result = CartService.add_item(
        product_id=product_id,
        quantity=quantity
    )

    return _service_response(result)


# ==============================================
# UPDATE PRODUCT QUANTITY
# ==============================================

@cart_bp.route("/api/update", methods=["POST"])
def update_quantity():

    data, error = _get_json_payload()

    if error is not None:
        return error

    if "product_id" not in data:

        return _error_response(
            "Product ID is required."
        )

    if "quantity" not in data:

        return _error_response(
            "Quantity is required."
        )

    result = CartService.update_quantity(
        product_id=data["product_id"],
        quantity=data["quantity"]
    )

    return _service_response(result)


# ==============================================
# REMOVE PRODUCT FROM CART
# ==============================================

@cart_bp.route("/api/remove", methods=["POST"])
def remove_item():

    data, error = _get_json_payload()

    if error is not None:
        return error

    if "product_id" not in data:

        return _error_response(
            "Product ID is required."
        )

    result = CartService.remove_item(
        product_id=data["product_id"]
    )

    return _service_response(result)


# ==============================================
# CLEAR SHOPPING CART
# ==============================================

@cart_bp.route("/api/clear", methods=["POST"])
def clear_cart():

    data, error = _get_json_payload()

    if error is not None:
        return error

    result = CartService.clear_cart()

    return _service_response(result)


# ==============================================
# VALIDATE CART BEFORE CHECKOUT
# ==============================================

@cart_bp.route("/api/validate", methods=["GET"])
def validate_cart():

    result = CartService.validate_cart()

    return _service_response(result)
