"""Database collection models package for Campus Commerce."""

from app.database.mongo import (
    approval_tokens_col,
    complaints_col,
    db,
    email_logs_col,
    exchange_requests_col,
    notifications_col,
    orders_col,
    products_col,
    reviews_col,
    search_history_col,
    students_col,
)

__all__ = [
    "db",
    "students_col",
    "products_col",
    "orders_col",
    "exchange_requests_col",
    "notifications_col",
    "email_logs_col",
    "approval_tokens_col",
    "reviews_col",
    "complaints_col",
    "search_history_col",
]
