from __future__ import annotations

from flask import Blueprint, jsonify, render_template

sitepart = Blueprint("sitepart", __name__, template_folder="templates", static_folder="static")


@sitepart.route("/colors/<palette>/")
def colors(palette: str):
    """Пример эндпоинта с палитрами цветов для напитков
    ---
    parameters:
      - name: palette
        in: path
        type: string
        enum: ['all', 'beverages', 'categories']
        required: true
        default: all
    responses:
      200:
        description: Палитры цветов связанные с напитками
    """
    colors_by_palette = {
        "beverages": ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"],
        "categories": ["#051F45", "#F2C4CD", "#A8D5E2", "#F9D4C6", "#E8B4BC"],
    }
    if palette == "all":
        result = colors_by_palette
    else:
        result = {palette: colors_by_palette.get(palette, [])}
    return jsonify(result)


@sitepart.route("/dashboard/")
def dashboard():
    """Страница дашборда для анализа продаж напитков."""
    return render_template("sitepart/dashboard.html")


@sitepart.route("/sales_report/")
def sales_report():
    """Отчёт по продажам за последнюю неделю."""
    return jsonify({
        "period": "Последние 7 дней",
        "total_revenue": 125000.50,
        "total_sales": 845,
        "top_drink": "Coca-Cola 0.5л",
        "top_category": "прохладительный",
        "average_daily_sales": 120.71
    })