"""Domain services package re-exporting email, AI, and pricing services."""

from app.ai.insights import generate_product_insight, run_price_prediction
from app.email.mailer import create_in_app_notification, send_student_email

__all__ = [
    "create_in_app_notification",
    "send_student_email",
    "run_price_prediction",
    "generate_product_insight",
]
