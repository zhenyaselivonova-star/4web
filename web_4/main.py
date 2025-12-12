from __future__ import annotations

from flask import Flask, jsonify, request, render_template, Blueprint
import json
import traceback
import os
import uuid
from datetime import datetime

app = Flask(__name__)

# Простое хранилище в памяти
sales_db = []

# Blueprints
main = Blueprint("main", __name__, template_folder="templates", static_folder="static")
api = Blueprint("api", __name__, url_prefix="/api")


# Валидация
class ValidationError(ValueError):
    pass


def validate_sale_data(data):
    """Валидация данных о продаже"""
    required = ['drink_name', 'drink_type', 'category', 'location', 'date',
                'price_rub', 'quantity_sold', 'customer_count', 'payment_method']

    for field in required:
        if field not in data or not data[field]:
            raise ValidationError(f'Missing required field: {field}')

    # Проверка типов
    try:
        data['price_rub'] = float(data['price_rub'])
        data['quantity_sold'] = int(data['quantity_sold'])
        data['customer_count'] = int(data['customer_count'])
    except (ValueError, TypeError):
        raise ValidationError('Numeric fields must be valid numbers')

    return data


@main.route("/")
def home():
    return render_template("index.html")


@main.route("/info")
def info():
    return jsonify({
        "name": "Drink Sales API",
        "version": "1.0",
        "description": "API для учёта продаж напитков",
        "docs_url": "/api/docs/"
    })


# Ручка для Swagger UI
@main.route("/api/docs/")
def swagger_ui():
    """Отображает Swagger UI"""
    return '''
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Drink Sales API - Swagger UI</title>
        <link rel="stylesheet" type="text/css" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
        <link rel="icon" type="image/png" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/favicon-32x32.png" sizes="32x32" />
        <style>
            html {
                box-sizing: border-box;
                overflow: -moz-scrollbars-vertical;
                overflow-y: scroll;
            }
            *, *:before, *:after {
                box-sizing: inherit;
            }
            body {
                margin: 0;
                background: #fafafa;
            }
            #swagger-ui {
                padding: 20px;
            }
        </style>
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js" charset="UTF-8"></script>
        <script>
            window.onload = function() {
                const ui = SwaggerUIBundle({
                    url: "/api/openapi.json",
                    dom_id: '#swagger-ui',
                    deepLinking: true,
                    presets: [
                        SwaggerUIBundle.presets.apis,
                    ],
                    plugins: [
                        SwaggerUIBundle.plugins.DownloadUrl
                    ],
                    layout: "BaseLayout",
                    defaultModelsExpandDepth: 1,
                    defaultModelExpandDepth: 1,
                    docExpansion: 'list',
                    tryItOutEnabled: true,
                    displayRequestDuration: true,
                    filter: true,
                    requestInterceptor: function(request) {
                        console.log('Request:', request);
                        return request;
                    },
                    responseInterceptor: function(response) {
                        console.log('Response:', response);
                        return response;
                    }
                });

                window.ui = ui;
            }
        </script>
    </body>
    </html>
    '''


# Генерация OpenAPI спецификации
@main.route("/api/openapi.json")
def openapi_spec():
    """Генерирует OpenAPI спецификацию"""
    spec = {
        "openapi": "3.0.0",
        "info": {
            "title": "Drink Sales API",
            "description": "API для учёта продаж напитков",
            "version": "1.0.0",
            "contact": {
                "name": "API Support",
                "url": "http://localhost:5000",
                "email": "support@drinksales.com"
            }
        },
        "servers": [
            {
                "url": "http://localhost:5000",
                "description": "Development server"
            },
            {
                "url": "http://localhost:8080",
                "description": "Production server (via Nginx)"
            }
        ],
        "tags": [
            {
                "name": "Sales",
                "description": "Операции с продажами напитков"
            },
            {
                "name": "Statistics",
                "description": "Статистические данные и отчёты"
            },
            {
                "name": "Reports",
                "description": "Отчёты по продажам"
            },
            {
                "name": "Testing",
                "description": "Тестовые эндпоинты"
            }
        ],
        "paths": {
            "/api/drink_sales": {
                "get": {
                    "tags": ["Sales"],
                    "summary": "Получить все продажи",
                    "description": "Возвращает список всех продаж с возможностью фильтрации и сортировки",
                    "parameters": [
                        {
                            "name": "drink_type",
                            "in": "query",
                            "schema": {"type": "string"},
                            "description": "Фильтр по типу напитка",
                            "required": False
                        },
                        {
                            "name": "sort_by",
                            "in": "query",
                            "schema": {"type": "string", "default": "date"},
                            "description": "Поле для сортировки",
                            "required": False
                        },
                        {
                            "name": "order",
                            "in": "query",
                            "schema": {"type": "string", "enum": ["asc", "desc"], "default": "asc"},
                            "description": "Порядок сортировки",
                            "required": False
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Успешный запрос",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "count": {"type": "integer", "example": 2},
                                            "data": {
                                                "type": "array",
                                                "items": {"$ref": "#/components/schemas/Sale"}
                                            }
                                        }
                                    },
                                    "examples": {
                                        "success": {
                                            "value": {
                                                "count": 2,
                                                "data": [
                                                    {
                                                        "id": "sale-202405-coca-cola-0.5л-a1b2c3d4",
                                                        "drink_name": "Coca-Cola 0.5л",
                                                        "drink_type": "газированный",
                                                        "category": "прохладительный",
                                                        "location": "ТЦ 'Афимолл', 1 этаж",
                                                        "date": "2024-05-15",
                                                        "price_rub": 120.5,
                                                        "quantity_sold": 150,
                                                        "total_revenue": 18075.0,
                                                        "customer_count": 145,
                                                        "profit_margin_percent": 30.5,
                                                        "top_selling_hour": 14,
                                                        "payment_method": "карта",
                                                        "created_at": "2024-05-15T10:30:00Z"
                                                    }
                                                ]
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "500": {
                            "description": "Ошибка сервера",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "post": {
                    "tags": ["Sales"],
                    "summary": "Создать новую продажу",
                    "description": "Добавляет новую запись о продаже напитка",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["drink_name", "drink_type", "category", "location", "date",
                                                 "price_rub", "quantity_sold", "customer_count", "payment_method"],
                                    "properties": {
                                        "drink_name": {"type": "string", "example": "Coca-Cola 0.5л"},
                                        "drink_type": {"type": "string", "example": "газированный"},
                                        "category": {"type": "string", "example": "прохладительный"},
                                        "location": {"type": "string", "example": "ТЦ Афимолл"},
                                        "date": {"type": "string", "format": "date", "example": "2024-05-15"},
                                        "price_rub": {"type": "number", "format": "float", "example": 120.5},
                                        "quantity_sold": {"type": "integer", "example": 10},
                                        "customer_count": {"type": "integer", "example": 1},
                                        "payment_method": {"type": "string", "example": "карта",
                                                           "enum": ["наличные", "карта", "онлайн"]},
                                        "profit_margin_percent": {"type": "number", "format": "float", "example": 30.5},
                                        "top_selling_hour": {"type": "integer", "example": 14}
                                    }
                                },
                                "examples": {
                                    "sample": {
                                        "value": {
                                            "drink_name": "Coca-Cola 0.5л",
                                            "drink_type": "газированный",
                                            "category": "прохладительный",
                                            "location": "ТЦ Афимолл",
                                            "date": "2024-05-20",
                                            "price_rub": 120.5,
                                            "quantity_sold": 10,
                                            "customer_count": 1,
                                            "payment_method": "карта",
                                            "profit_margin_percent": 30.5,
                                            "top_selling_hour": 14
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {
                            "description": "Продажа успешно создана",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Sale"}
                                }
                            }
                        },
                        "400": {
                            "description": "Неверный запрос",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "500": {"description": "Ошибка сервера"}
                    }
                }
            },
            "/api/drink_sales/{sale_id}": {
                "get": {
                    "tags": ["Sales"],
                    "summary": "Получить конкретную продажу",
                    "description": "Возвращает информацию о конкретной продаже по её ID",
                    "parameters": [{
                        "name": "sale_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": "ID продажи",
                        "example": "sale-202405-coca-cola-0.5л-a1b2c3d4"
                    }],
                    "responses": {
                        "200": {
                            "description": "Продажа найдена",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Sale"}
                                }
                            }
                        },
                        "404": {
                            "description": "Продажа не найдена",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "put": {
                    "tags": ["Sales"],
                    "summary": "Обновить продажу",
                    "description": "Обновляет информацию о существующей продаже",
                    "parameters": [{
                        "name": "sale_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": "ID продажи"
                    }],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "drink_name": {"type": "string"},
                                        "drink_type": {"type": "string"},
                                        "category": {"type": "string"},
                                        "location": {"type": "string"},
                                        "date": {"type": "string", "format": "date"},
                                        "price_rub": {"type": "number", "format": "float"},
                                        "quantity_sold": {"type": "integer"},
                                        "customer_count": {"type": "integer"},
                                        "payment_method": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "Продажа обновлена",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Sale"}
                                }
                            }
                        },
                        "404": {"description": "Продажа не найдена"}
                    }
                },
                "delete": {
                    "tags": ["Sales"],
                    "summary": "Удалить продажу",
                    "description": "Удаляет продажу по её ID",
                    "parameters": [{
                        "name": "sale_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": "ID продажи"
                    }],
                    "responses": {
                        "200": {
                            "description": "Продажа удалена",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {"type": "string", "example": "deleted"}
                                        }
                                    }
                                }
                            }
                        },
                        "404": {"description": "Продажа не найдена"}
                    }
                }
            },
            "/api/drink_sales/stats": {
                "get": {
                    "tags": ["Statistics"],
                    "summary": "Статистика по продажам",
                    "description": "Возвращает базовую статистику по всем продажам",
                    "responses": {
                        "200": {
                            "description": "Статистика получена",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "total_sales": {
                                                "type": "object",
                                                "properties": {
                                                    "count": {"type": "integer", "example": 2}
                                                }
                                            },
                                            "price_rub": {
                                                "type": "object",
                                                "properties": {
                                                    "min": {"type": "number", "example": 89.99},
                                                    "max": {"type": "number", "example": 120.5},
                                                    "avg": {"type": "number", "example": 105.25},
                                                    "sum": {"type": "number", "example": 210.5}
                                                }
                                            },
                                            "total_revenue": {
                                                "type": "object",
                                                "properties": {
                                                    "sum": {"type": "number", "example": 25724.15}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/drink_sales/revenue_by_type": {
                "get": {
                    "tags": ["Statistics"],
                    "summary": "Выручка по типам напитков",
                    "description": "Возвращает суммарную выручку для каждого типа напитка",
                    "responses": {
                        "200": {
                            "description": "Статистика по типам напитков",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "additionalProperties": {
                                            "type": "number"
                                        },
                                        "example": {
                                            "газированный": 18075.0,
                                            "сок": 7649.15
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/drink_sales/daily_report": {
                "get": {
                    "tags": ["Reports"],
                    "summary": "Отчёт по продажам за день",
                    "description": "Возвращает детальный отчёт по продажам за указанную дату",
                    "parameters": [
                        {
                            "name": "date",
                            "in": "query",
                            "schema": {"type": "string", "format": "date"},
                            "description": "Дата отчёта в формате YYYY-MM-DD (по умолчанию - сегодня)",
                            "required": False
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Отчёт успешно сгенерирован",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "date": {"type": "string", "example": "2024-05-15"},
                                            "total_sales": {"type": "integer", "example": 3},
                                            "total_revenue": {"type": "number", "example": 1807.5},
                                            "total_quantity_sold": {"type": "integer", "example": 150},
                                            "unique_drinks": {"type": "integer", "example": 3},
                                            "top_drink": {
                                                "type": "object",
                                                "properties": {
                                                    "name": {"type": "string", "example": "Coca-Cola 0.5л"},
                                                    "quantity_sold": {"type": "integer", "example": 150}
                                                }
                                            },
                                            "average_receipt": {"type": "number", "example": 602.5}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/test": {
                "get": {
                    "tags": ["Testing"],
                    "summary": "Тест API",
                    "description": "Проверяет работоспособность API",
                    "responses": {
                        "200": {
                            "description": "API работает",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {"type": "string", "example": "ok"},
                                            "message": {"type": "string", "example": "API is working"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/api/test_json": {
                "post": {
                    "tags": ["Testing"],
                    "summary": "Тест JSON парсинга",
                    "description": "Тестирует обработку JSON данных",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "test_field": {"type": "string", "example": "test_value"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "JSON успешно обработан",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "success": {"type": "boolean"},
                                            "received": {"type": "object"},
                                            "message": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "400": {"description": "Неверный JSON"}
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "Sale": {
                    "type": "object",
                    "required": ["id", "drink_name", "drink_type", "location", "date", "price_rub", "quantity_sold"],
                    "properties": {
                        "id": {
                            "type": "string",
                            "description": "Уникальный идентификатор продажи",
                            "example": "sale-a1b2c3d4"
                        },
                        "drink_name": {
                            "type": "string",
                            "description": "Название напитка",
                            "example": "Coca-Cola 0.5л"
                        },
                        "drink_type": {
                            "type": "string",
                            "description": "Тип напитка",
                            "example": "газированный"
                        },
                        "category": {
                            "type": "string",
                            "description": "Категория напитка",
                            "example": "прохладительный"
                        },
                        "location": {
                            "type": "string",
                            "description": "Место продажи",
                            "example": "ТЦ Афимолл"
                        },
                        "date": {
                            "type": "string",
                            "format": "date",
                            "description": "Дата продажи",
                            "example": "2024-05-15"
                        },
                        "price_rub": {
                            "type": "number",
                            "format": "float",
                            "description": "Цена в рублях",
                            "example": 120.5
                        },
                        "quantity_sold": {
                            "type": "integer",
                            "description": "Количество проданных единиц",
                            "example": 10
                        },
                        "total_revenue": {
                            "type": "number",
                            "format": "float",
                            "description": "Общая выручка",
                            "example": 1205.0
                        },
                        "customer_count": {
                            "type": "integer",
                            "description": "Количество клиентов",
                            "example": 1
                        },
                        "payment_method": {
                            "type": "string",
                            "description": "Способ оплаты",
                            "enum": ["наличные", "карта", "онлайн"],
                            "example": "карта"
                        },
                        "profit_margin_percent": {
                            "type": "number",
                            "format": "float",
                            "description": "Процент маржи прибыли",
                            "example": 30.5
                        },
                        "top_selling_hour": {
                            "type": "integer",
                            "description": "Час пиковых продаж (0-23)",
                            "minimum": 0,
                            "maximum": 23,
                            "example": 14
                        },
                        "created_at": {
                            "type": "string",
                            "format": "date-time",
                            "description": "Время создания записи",
                            "example": "2024-05-15T10:30:00Z"
                        },
                        "updated_at": {
                            "type": "string",
                            "format": "date-time",
                            "description": "Время последнего обновления",
                            "example": "2024-05-15T11:30:00Z"
                        }
                    }
                }
            }
        }
    }

    return jsonify(spec)


# API эндпоинты (оставляем оригинальные функции без изменений)
@api.route("/drink_sales", methods=["GET"])
def get_sales():
    """Получить все продажи"""
    try:
        filtered = sales_db.copy()

        drink_type = request.args.get('drink_type')
        if drink_type:
            filtered = [s for s in filtered if s.get('drink_type') == drink_type]

        sort_by = request.args.get('sort_by', 'date')
        reverse = request.args.get('order', 'asc') == 'desc'

        if filtered and sort_by in filtered[0]:
            filtered.sort(key=lambda x: x.get(sort_by, ''), reverse=reverse)

        return jsonify({
            "count": len(filtered),
            "data": filtered
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api.route("/drink_sales", methods=["POST"])
def create_sale():
    """Создать новую продажу"""
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400

        data = request.get_json()
        validated = validate_sale_data(data)

        sale = {
            "id": f"sale-{uuid.uuid4().hex[:8]}",
            "drink_name": validated['drink_name'],
            "drink_type": validated['drink_type'],
            "category": validated['category'],
            "location": validated['location'],
            "date": validated['date'],
            "price_rub": validated['price_rub'],
            "quantity_sold": validated['quantity_sold'],
            "customer_count": validated['customer_count'],
            "payment_method": validated['payment_method'],
            "total_revenue": validated['price_rub'] * validated['quantity_sold'],
            "created_at": datetime.now().isoformat()
        }

        if 'profit_margin_percent' in validated:
            sale['profit_margin_percent'] = float(validated['profit_margin_percent'])
        if 'top_selling_hour' in validated:
            sale['top_selling_hour'] = int(validated['top_selling_hour'])

        sales_db.append(sale)
        return jsonify(sale), 201

    except ValidationError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@api.route("/drink_sales/<sale_id>", methods=["GET"])
def get_sale(sale_id):
    for sale in sales_db:
        if sale.get('id') == sale_id:
            return jsonify(sale)
    return jsonify({"error": "Sale not found"}), 404


@api.route("/drink_sales/<sale_id>", methods=["PUT"])
def update_sale(sale_id):
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400

        data = request.get_json()

        for i, sale in enumerate(sales_db):
            if sale.get('id') == sale_id:
                for key, value in data.items():
                    if key not in ['id', 'created_at']:
                        if key in ['price_rub', 'profit_margin_percent']:
                            sales_db[i][key] = float(value)
                        elif key in ['quantity_sold', 'customer_count', 'top_selling_hour']:
                            sales_db[i][key] = int(value)
                        else:
                            sales_db[i][key] = value

                if 'price_rub' in data or 'quantity_sold' in data:
                    price = sales_db[i].get('price_rub', 0)
                    quantity = sales_db[i].get('quantity_sold', 0)
                    sales_db[i]['total_revenue'] = price * quantity

                sales_db[i]['updated_at'] = datetime.now().isoformat()
                return jsonify(sales_db[i])

        return jsonify({"error": "Sale not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api.route("/drink_sales/<sale_id>", methods=["DELETE"])
def delete_sale(sale_id):
    global sales_db
    initial_length = len(sales_db)
    sales_db = [s for s in sales_db if s.get('id') != sale_id]

    if len(sales_db) == initial_length:
        return jsonify({"error": "Sale not found"}), 404

    return jsonify({"status": "deleted"})


@api.route("/drink_sales/stats", methods=["GET"])
def get_stats():
    if not sales_db:
        return jsonify({"total_sales": {"count": 0}})

    stats = {
        "total_sales": {"count": len(sales_db)},
        "price_rub": {
            "min": min(s.get('price_rub', 0) for s in sales_db),
            "max": max(s.get('price_rub', 0) for s in sales_db),
            "avg": sum(s.get('price_rub', 0) for s in sales_db) / len(sales_db),
            "sum": sum(s.get('price_rub', 0) for s in sales_db)
        },
        "total_revenue": {
            "sum": sum(s.get('total_revenue', 0) for s in sales_db)
        }
    }

    return jsonify(stats)


@api.route("/drink_sales/revenue_by_type", methods=["GET"])
def revenue_by_type():
    revenue = {}
    for sale in sales_db:
        drink_type = sale.get('drink_type', 'unknown')
        total = sale.get('total_revenue', 0)
        revenue[drink_type] = revenue.get(drink_type, 0) + total

    return jsonify(revenue)


@api.route("/drink_sales/daily_report", methods=["GET"])
def daily_report():
    target_date = request.args.get('date')
    if not target_date:
        target_date = datetime.now().strftime('%Y-%m-%d')

    daily_sales = [s for s in sales_db if s.get('date') == target_date]

    if not daily_sales:
        return jsonify({
            "date": target_date,
            "message": "Нет продаж за этот день"
        })

    total_revenue = sum(s.get('total_revenue', 0) for s in daily_sales)
    total_quantity = sum(s.get('quantity_sold', 0) for s in daily_sales)
    unique_drinks = len(set(s.get('drink_name') for s in daily_sales))

    drink_counts = {}
    for sale in daily_sales:
        name = sale.get('drink_name', '')
        quantity = sale.get('quantity_sold', 0)
        drink_counts[name] = drink_counts.get(name, 0) + quantity

    top_drink = max(drink_counts.items(), key=lambda x: x[1]) if drink_counts else ("нет данных", 0)

    return jsonify({
        "date": target_date,
        "total_sales": len(daily_sales),
        "total_revenue": round(total_revenue, 2),
        "total_quantity_sold": total_quantity,
        "unique_drinks": unique_drinks,
        "top_drink": {
            "name": top_drink[0],
            "quantity_sold": top_drink[1]
        },
        "average_receipt": round(total_revenue / len(daily_sales), 2) if daily_sales else 0
    })


@api.route("/test", methods=["GET"])
def test():
    return jsonify({"status": "ok", "message": "API is working"})


@api.route("/test_json", methods=["POST"])
def test_json():
    try:
        data = request.get_json()
        return jsonify({
            "success": True,
            "received": data,
            "message": "JSON parsed successfully"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400


# Регистрируем Blueprints
app.register_blueprint(main)
app.register_blueprint(api)


# Инициализация тестовых данных
def init_test_data():
    if len(sales_db) == 0:
        sales_db.extend([
            {
                "id": "sale-202405-coca-cola-0.5л-a1b2c3d4",
                "drink_name": "Coca-Cola 0.5л",
                "drink_type": "газированный",
                "category": "прохладительный",
                "location": "ТЦ 'Афимолл', 1 этаж",
                "date": "2024-05-15",
                "price_rub": 120.5,
                "quantity_sold": 150,
                "total_revenue": 18075.0,
                "customer_count": 145,
                "profit_margin_percent": 30.5,
                "top_selling_hour": 14,
                "payment_method": "карта",
                "created_at": "2024-05-15T10:30:00Z"
            },
            {
                "id": "sale-202405-яблочный-сок-e5f6g7h8",
                "drink_name": "Яблочный сок 1л",
                "drink_type": "сок",
                "category": "прохладительный",
                "location": "Супермаркет 'Пятёрочка'",
                "date": "2024-05-16",
                "price_rub": 89.99,
                "quantity_sold": 85,
                "total_revenue": 7649.15,
                "customer_count": 80,
                "profit_margin_percent": 25.0,
                "top_selling_hour": 18,
                "payment_method": "наличные",
                "created_at": "2024-05-16T09:15:00Z"
            }
        ])


if __name__ == "__main__":
    init_test_data()

    print("=" * 60)
    print("🚀 Запуск Drink Sales API")
    print("📊 Порт: 5000")
    print("🌐 Главная страница: http://localhost:5000")
    print("📚 Документация API (Swagger UI): http://localhost:5000/api/docs/")
    print("🔍 Спецификация OpenAPI: http://localhost:5000/api/openapi.json")
    print(f"✅ Загружено {len(sales_db)} тестовых записей о продажах")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=5000)