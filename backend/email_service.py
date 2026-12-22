import os
import html
import ssl
import smtplib
from email.message import EmailMessage
from typing import Dict, Any

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(ROOT_DIR, ".env")


def _load_dotenv_if_present() -> None:
    """Loads simple KEY=VALUE entries from the project root .env file without external dependencies."""
    if not os.path.exists(ENV_FILE):
        return
    try:
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError:
        pass


def get_smtp_config() -> Dict[str, Any]:
    _load_dotenv_if_present()
    host = os.environ.get("SMTP_HOST", "").strip()
    port_raw = os.environ.get("SMTP_PORT", "587").strip()
    try:
        port = int(port_raw)
    except ValueError:
        port = 587
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip()
    from_email = os.environ.get("SMTP_FROM", user).strip()
    use_ssl_env = os.environ.get("SMTP_USE_SSL", "").strip().lower()
    use_tls_env = os.environ.get("SMTP_USE_TLS", "true").strip().lower()

    use_ssl = use_ssl_env == "true" or (use_ssl_env == "" and port == 465)
    use_tls = use_tls_env != "false" and not use_ssl

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "from_email": from_email,
        "use_ssl": use_ssl,
        "use_tls": use_tls,
    }


def is_smtp_configured() -> bool:
    cfg = get_smtp_config()
    return bool(cfg["host"] and cfg["user"] and cfg["password"])


def send_password_reset_email(
    to_email: str,
    full_name: str,
    code: str,
    expires_in_minutes: int = 15,
) -> Dict[str, Any]:
    """
    Sends a password reset verification code email via SMTP.
    If SMTP environment variables are not configured, logs a notice on the server
    console and returns {"sent": False, "mode": "not_configured"} without crashing.
    """
    cfg = get_smtp_config()
    if not (cfg["host"] and cfg["user"] and cfg["password"]):
        print(
            "[EmailService] SMTP not configured (set SMTP_HOST, SMTP_USER, SMTP_PASSWORD in .env). "
            f"Password reset requested for {to_email}."
        )
        return {"sent": False, "mode": "not_configured"}

    safe_name = (full_name or "User").strip()
    safe_name_html = html.escape(safe_name)
    msg = EmailMessage()
    msg["Subject"] = "Entrance Sahaayi — Password Reset Verification Code"
    msg["From"] = cfg["from_email"] or cfg["user"]
    msg["To"] = to_email

    plain_body = (
        f"Hello {safe_name},\n\n"
        f"We received a request to reset the password for your Entrance Sahaayi account.\n\n"
        f"Your 6-digit verification code is: {code}\n\n"
        f"This code will expire in {expires_in_minutes} minutes.\n"
        f"If you did not request a password reset, you can safely ignore this email.\n\n"
        f"— Entrance Sahaayi Support"
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 10px; color: #1e293b;">
        <h2 style="margin-top: 0; color: #1d4ed8;">Entrance Sahaayi</h2>
        <p>Hello {safe_name_html},</p>
        <p>We received a request to reset the password for your Entrance Sahaayi account.</p>
        <div style="margin: 20px 0; padding: 14px 20px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; text-align: center;">
            <div style="font-size: 12px; color: #475569; margin-bottom: 4px;">Your Verification Code</div>
            <div style="font-size: 28px; font-weight: bold; letter-spacing: 6px; color: #1e3a8a;">{code}</div>
        </div>
        <p style="font-size: 14px; color: #475569;">This code expires in <strong>{expires_in_minutes} minutes</strong>. Enter it on the Forgot Password screen to set a new password.</p>
        <p style="font-size: 13px; color: #64748b;">If you did not request a password reset, you can safely ignore this email.</p>
    </div>
    """

    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    context = ssl.create_default_context()
    if cfg["use_ssl"]:
        with smtplib.SMTP_SSL(cfg["host"], cfg["port"], context=context, timeout=15) as server:
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
            if cfg["use_tls"]:
                server.starttls(context=context)
            server.login(cfg["user"], cfg["password"])
            server.send_message(msg)

    return {"sent": True, "mode": "smtp"}
