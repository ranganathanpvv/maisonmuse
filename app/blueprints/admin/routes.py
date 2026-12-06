from app.blueprints.admin import admin_bp

@admin_bp.route('/')
def dashboard():
    return "Admin Dashboard Placeholder"