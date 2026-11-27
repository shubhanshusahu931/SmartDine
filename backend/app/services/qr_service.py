import os
import secrets
from typing import Optional
import qrcode
from app.config import settings


def generate_table_token() -> str:
    """Generate a cryptographically secure URL-safe token for table QR codes."""
    return secrets.token_urlsafe(24)


def generate_qr_code_image(
    table_id: int,
    table_number: str,
    token: str,
    restaurant_name: str = "SmartDine",
    base_url: Optional[str] = None,
) -> str:
    """
    Generates a stylized QR code pointing to the table menu URL, saves it,
    and returns the relative file path.
    """
    os.makedirs(settings.QR_DIR, exist_ok=True)
    effective_base = (base_url or settings.BASE_URL).rstrip("/")
    qr_url = f"{effective_base}/customer/menu.html?token={token}"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_url)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color="#101114", back_color="#FFFFFF").convert("RGB")

    filename = f"table_{table_id}_{token[:10]}.png"
    file_path = os.path.join(settings.QR_DIR, filename)
    qr_img.save(file_path)

    return f"/generated_qr/{filename}"
