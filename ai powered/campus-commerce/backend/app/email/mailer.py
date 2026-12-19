"""Gmail SMTP notification & email delivery logging service."""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
import re
import smtplib
import socket
import uuid
import httpx

from app.config import settings
from app.database.mongo import email_logs_col, notifications_col, students_col, utc_now


def create_in_app_notification(student_id: str, notification_type: str, message: str):
    notifications_col.insert_one(
        {
            "notification_id": f"NTF-{uuid.uuid4().hex[:8].upper()}",
            "student_id": student_id,
            "notification_type": notification_type,
            "message": message,
            "read_status": False,
            "created_at": utc_now(),
        }
    )


def send_student_email(
    receiver_student_id: str,
    email_type: str,
    subject: str,
    plain_body: str,
    html_body: str | None = None,
    sender_student_id: str = "SYSTEM",
) -> dict:
    """Dynamically fetch receiver email from Students collection, send via Gmail SMTP (or log simulated), and record in Email Logs."""
    receiver = students_col.find_one({"student_id": receiver_student_id})
    if not receiver or not receiver.get("email"):
        log_doc = {
            "email_id": f"EML-{uuid.uuid4().hex[:8].upper()}",
            "sender_student_id": sender_student_id,
            "receiver_student_id": receiver_student_id,
            "receiver_email": None,
            "email_type": email_type,
            "subject": subject,
            "delivery_status": "FAILED_NO_RECEIVER_EMAIL",
            "sent_at": utc_now(),
        }
        email_logs_col.insert_one(log_doc)
        return log_doc

    receiver_email = receiver["email"]
    delivery_status = "SIMULATED_NO_SMTP_CREDENTIALS"
    error_detail = None

    if settings.SMTP_EMAIL and settings.SMTP_APP_PASSWORD:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_EMAIL
        msg["To"] = receiver_email
        msg.attach(MIMEText(plain_body, "plain", "utf-8"))
        if html_body:
            msg.attach(MIMEText(html_body, "html", "utf-8"))

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as server:
                server.ehlo()
                server.starttls()
                server.login(settings.SMTP_EMAIL, settings.SMTP_APP_PASSWORD)
                server.sendmail(settings.SMTP_EMAIL, [receiver_email], msg.as_string())
            delivery_status = "SENT_SMTP"
        except Exception as exc:
            delivery_status = "SMTP_ERROR"
            error_detail = str(exc)

    log_doc = {
        "email_id": f"EML-{uuid.uuid4().hex[:8].upper()}",
        "sender_student_id": sender_student_id,
        "receiver_student_id": receiver_student_id,
        "receiver_email": receiver_email,
        "email_type": email_type,
        "subject": subject,
        "body_preview": plain_body[:400],
        "delivery_status": delivery_status,
        "error_detail": error_detail,
        "sent_at": utc_now(),
    }
    email_logs_col.insert_one(log_doc)
    log_doc.pop("_id", None)
    return log_doc


def mask_phone_number(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 4:
        return "****"
    return ("*" * max(4, len(digits) - 4)) + digits[-4:]


def send_phone_otp_sms(phone: str, otp: str, student_name: str, student_id: str) -> dict:
    """Send 6-digit OTP to registered phone via Twilio or Fast2SMS when configured in .env."""
    digits = re.sub(r"\D", "", phone or "")
    if not digits:
        return {"delivery_status": "FAILED_NO_PHONE", "masked_phone": "****"}

    e164 = f"+91{digits}" if len(digits) == 10 else f"+{digits}"
    sms_text = (
        f"Campus Commerce OTP: {otp}. Valid for 10 minutes to reset password for {student_id}. "
        f"Do not share this OTP."
    )
    status = "SIMULATED_NO_SMS_GATEWAY"
    error_detail = None

    if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_FROM_NUMBER:
        try:
            resp = httpx.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json",
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                data={"From": settings.TWILIO_FROM_NUMBER, "To": e164, "Body": sms_text},
                timeout=10.0,
            )
            status = "SENT_SMS_TWILIO" if resp.status_code in (200, 201) else f"SMS_HTTP_{resp.status_code}"
        except Exception as exc:
            status = "SMS_ERROR"
            error_detail = str(exc)
    elif settings.FAST2SMS_API_KEY and len(digits) >= 10:
        try:
            resp = httpx.post(
                "https://www.fast2sms.com/dev/bulkV2",
                headers={"authorization": settings.FAST2SMS_API_KEY},
                json={"route": "q", "message": sms_text, "numbers": digits[-10:]},
                timeout=10.0,
            )
            status = "SENT_SMS_FAST2SMS" if resp.status_code == 200 else f"SMS_HTTP_{resp.status_code}"
        except Exception as exc:
            status = "SMS_ERROR"
            error_detail = str(exc)

    log_doc = {
        "email_id": f"SMS-{uuid.uuid4().hex[:8].upper()}",
        "sender_student_id": "SYSTEM",
        "receiver_student_id": student_id,
        "receiver_email": mask_phone_number(digits),
        "email_type": "PASSWORD_RESET_SMS_OTP",
        "subject": f"Phone OTP to {mask_phone_number(digits)}",
        "body_preview": f"OTP sent to {mask_phone_number(digits)} for {student_name}",
        "delivery_status": status,
        "error_detail": error_detail,
        "sent_at": utc_now(),
    }
    email_logs_col.insert_one(log_doc)
    log_doc.pop("_id", None)
    return {"delivery_status": status, "masked_phone": mask_phone_number(digits)}


def _resolve_reachable_frontend_url() -> str:
    """Resolve a phone/LAN-reachable frontend URL so email approval buttons don't hit 127.0.0.1."""
    base = settings.FRONTEND_BASE_URL.rstrip("/")
    if not any(h in base for h in ("127.0.0.1", "localhost")) or os.environ.get("PYTEST_CURRENT_TEST"):
        return base
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            lan_ip = s.getsockname()[0]
        if lan_ip and not lan_ip.startswith("127."):
            return base.replace("127.0.0.1", lan_ip).replace("localhost", lan_ip)
    except Exception:
        pass
    return base


def send_order_request_email(
    seller: dict,
    buyer: dict,
    product: dict,
    order_id: str,
    approve_token: str,
    reject_token: str,
) -> dict:
    base_url = _resolve_reachable_frontend_url()
    approve_url = f"{base_url}/seller-approval?token={approve_token}&action=APPROVE"
    reject_url = f"{base_url}/seller-approval?token={reject_token}&action=REJECT"

    subject = "New Product Order Request – Campus Commerce"
    plain_body = (
        f"Hello {seller['name']},\n\n"
        f"A student is interested in purchasing your product.\n\n"
        f"Product: {product['product_name']}\n"
        f"Buyer: {buyer['name']}\n"
        f"Buyer Student ID: {buyer['student_id']}\n"
        f"Order ID: {order_id}\n\n"
        f"Please review this order request.\n\n"
        f"[APPROVE ORDER]: {approve_url}\n"
        f"[REJECT ORDER]: {reject_url}\n"
    )
    html_body = f"""
    <div style="font-family:Segoe UI,sans-serif;max-width:560px;margin:auto;border:1px solid #e2e8f0;border-radius:12px;overflow:hidden;">
      <div style="background:#0B2545;color:#ffffff;padding:18px 24px;">
        <h2 style="margin:0;">Campus Commerce — New Product Order Request</h2>
      </div>
      <div style="padding:22px 24px;color:#1e293b;">
        <p>Hello <strong>{seller['name']}</strong>,</p>
        <p>A student is interested in purchasing your product.</p>
        <table style="width:100%;border-collapse:collapse;margin:14px 0;background:#f8fafc;border-radius:8px;">
          <tr><td style="padding:8px 12px;"><strong>Product:</strong></td><td style="padding:8px 12px;">{product['product_name']}</td></tr>
          <tr><td style="padding:8px 12px;"><strong>Buyer:</strong></td><td style="padding:8px 12px;">{buyer['name']}</td></tr>
          <tr><td style="padding:8px 12px;"><strong>Buyer Student ID:</strong></td><td style="padding:8px 12px;">{buyer['student_id']}</td></tr>
          <tr><td style="padding:8px 12px;"><strong>Order ID:</strong></td><td style="padding:8px 12px;">{order_id}</td></tr>
        </table>
        <p>Please review this order request:</p>
        <div style="margin-top:18px;">
          <a href="{approve_url}" style="display:inline-block;background:#16a34a;color:#ffffff;padding:11px 20px;border-radius:8px;text-decoration:none;font-weight:700;margin-right:10px;">APPROVE ORDER</a>
          <a href="{reject_url}" style="display:inline-block;background:#dc2626;color:#ffffff;padding:11px 20px;border-radius:8px;text-decoration:none;font-weight:700;">REJECT ORDER</a>
        </div>
      </div>
    </div>
    """
    return send_student_email(
        receiver_student_id=seller["student_id"],
        sender_student_id=buyer["student_id"],
        email_type="NEW_PURCHASE_REQUEST",
        subject=subject,
        plain_body=plain_body,
        html_body=html_body,
    )


def send_exchange_request_email(
    owner: dict,
    requester: dict,
    requested_product: dict,
    offered_product: dict,
    exchange_id: str,
    approve_token: str,
    reject_token: str,
) -> dict:
    base_url = _resolve_reachable_frontend_url()
    approve_url = f"{base_url}/seller-approval?type=exchange&token={approve_token}&action=APPROVE"
    reject_url = f"{base_url}/seller-approval?type=exchange&token={reject_token}&action=REJECT"

    subject = "New Product Exchange Request – Campus Commerce"
    plain_body = (
        f"Hello {owner['name']},\n\n"
        f"{requester['name']} ({requester['student_id']}) proposed an exchange for your item '{requested_product['product_name']}'.\n"
        f"Offered in exchange: {offered_product['product_name']} ({offered_product['condition']})\n"
        f"Exchange ID: {exchange_id}\n\n"
        f"[APPROVE EXCHANGE]: {approve_url}\n"
        f"[REJECT EXCHANGE]: {reject_url}\n"
    )
    return send_student_email(
        receiver_student_id=owner["student_id"],
        sender_student_id=requester["student_id"],
        email_type="EXCHANGE_REQUEST",
        subject=subject,
        plain_body=plain_body,
    )
