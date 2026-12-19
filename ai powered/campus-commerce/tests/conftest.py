import os
import sys
import pytest

os.environ["MONGO_DB_NAME"] = "campus_commerce_v2_pytest"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
for p in (ROOT, BACKEND):
    if p not in sys.path:
        sys.path.insert(0, p)

from fastapi.testclient import TestClient
from app.config import settings
from app.database.mongo import client, init_database
from main import app


@pytest.fixture(scope="session", autouse=True)
def clean_test_db():
    # Disable real external SMTP/SMS during automated pytest runs
    settings.SMTP_EMAIL = ""
    settings.SMTP_APP_PASSWORD = ""
    settings.TWILIO_ACCOUNT_SID = ""
    settings.FAST2SMS_API_KEY = ""
    client.drop_database("campus_commerce_v2_pytest")
    init_database()
    yield
    client.drop_database("campus_commerce_v2_pytest")


@pytest.fixture()
def api_client():
    with TestClient(app) as c:
        yield c
