"""Configuration settings for SmartSwapEV IoT Tier 2 Backend Server."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# Có thể đổi thư mục dữ liệu khi triển khai (VD: ổ đĩa bền vững trên cloud)
DATA_DIR = Path(os.environ.get("SMARTSWAP_DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = DATA_DIR / "smartswapev.db"

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000

# KHI CÔNG KHAI LÊN INTERNET: hãy đặt biến môi trường SMARTSWAP_SECRET để token không bị giả mạo
HMAC_SECRET = os.environ.get("SMARTSWAP_SECRET", "smartswapev-hust-ktpmud-2026-secret-key")
TOKEN_TTL_SECONDS = 86400 * 7  # 7 days
QR_TOKEN_TTL_SECONDS = 300     # 5 minutes
HEARTBEAT_TIMEOUT_SECONDS = 15
WATCHDOG_INTERVAL_SECONDS = 5

DEFAULT_SWAP_BASE_FEE_VND = 10000
DEFAULT_PRICE_PER_KWH_VND = 5000
DEFAULT_BATTERY_CAPACITY_WH = 1800.0  # 60V 30Ah LFP pack = 1800 Wh

# Đăng nhập OTP qua SMS (cổng SMS được mô phỏng trong môi trường demo)
OTP_TTL_SECONDS = 180
OTP_RESEND_COOLDOWN_SECONDS = 30
OTP_MAX_ATTEMPTS = 5

# Khuyến mãi & chỉ số xanh
WELCOME_BONUS_VND = 50000
KM_PER_KWH = 33.0             # Xe máy điện trung bình ~3 kWh/100 km
CO2_SAVED_KG_PER_KWH = 0.8    # So với xe xăng tương đương, đã trừ phát thải lưới điện
