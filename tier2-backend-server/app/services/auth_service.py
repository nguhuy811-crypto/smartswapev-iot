"""Authentication: password (username / phone / Gmail), SMS OTP, registration,
biometric device login (Touch ID / vân tay / Windows Hello), HMAC tokens, RFID and dynamic QR."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time

from app.database.db import hash_password, verify_password
from app.domain.models import AppError
from app.repositories.user_repo import UserRepository, normalize_phone
from config import (
    HMAC_SECRET,
    OTP_MAX_ATTEMPTS,
    OTP_RESEND_COOLDOWN_SECONDS,
    OTP_TTL_SECONDS,
    QR_TOKEN_TTL_SECONDS,
    TOKEN_TTL_SECONDS,
    WELCOME_BONUS_VND,
)

PHONE_RE = re.compile(r"^0\d{9}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


class AuthService:
    """Handles every login channel, token signing/verification, RFID and dynamic QR tokens."""

    def __init__(self, user_repo: UserRepository, secret: str = HMAC_SECRET):
        self.user_repo = user_repo
        self.secret = secret.encode("utf-8")
        self._otp_lock = threading.Lock()
        self._otp_store: dict[str, dict] = {}

    # ------------------------------------------------------------------ tokens
    def _sign_payload(self, payload: dict) -> str:
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        sig = hmac.new(self.secret, b64.encode("ascii"), hashlib.sha256).hexdigest()
        return f"{b64}.{sig}"

    def _verify_signed_payload(self, token: str) -> dict:
        try:
            b64, sig = token.split(".", 1)
        except ValueError as exc:
            raise AppError("Token không đúng định dạng", 401, "INVALID_TOKEN") from exc
        expected_sig = hmac.new(self.secret, b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            raise AppError("Chữ ký token không hợp lệ", 401, "INVALID_TOKEN")
        padding = "=" * (-len(b64) % 4)
        try:
            payload = json.loads(base64.urlsafe_b64decode(b64 + padding).decode("utf-8"))
        except Exception as exc:
            raise AppError("Không giải mã được token", 401, "INVALID_TOKEN") from exc
        if payload.get("exp", 0) < int(time.time()):
            raise AppError("Token đã hết hạn", 401, "TOKEN_EXPIRED")
        return payload

    def _session(self, user: dict, channel: str) -> dict:
        now = int(time.time())
        token = self._sign_payload(
            {
                "typ": "ACCESS",
                "sub": user["id"],
                "username": user["username"],
                "role": user["role"],
                "amr": channel,  # authentication method reference
                "iat": now,
                "exp": now + TOKEN_TTL_SECONDS,
            }
        )
        public_user = dict(user)
        public_user.pop("password_hash", None)
        return {"token": token, "user": public_user, "login_method": channel}

    def authenticate_bearer(self, auth_header: str | None) -> dict:
        if not auth_header or not auth_header.startswith("Bearer "):
            raise AppError("Thiếu header Authorization Bearer", 401, "UNAUTHORIZED")
        payload = self._verify_signed_payload(auth_header[7:].strip())
        if payload.get("typ") != "ACCESS":
            raise AppError("Loại token không hợp lệ", 401, "INVALID_TOKEN")
        user = self.user_repo.get_by_id(int(payload["sub"]))
        if not user:
            raise AppError("Tài khoản không tồn tại", 401, "UNAUTHORIZED")
        return user

    # --------------------------------------------------------- password login
    def login(self, identifier: str, password: str) -> dict:
        """Đăng nhập bằng SĐT, Gmail/email hoặc tên đăng nhập + mật khẩu."""
        user = self.user_repo.get_by_identifier(identifier)
        if not user or not verify_password(password, user["password_hash"]):
            raise AppError("Sai số điện thoại/Gmail hoặc mật khẩu", 401, "INVALID_CREDENTIALS")
        return self._session(user, "PASSWORD")

    def register(self, full_name: str, phone: str, email: str, password: str, vehicle_plate: str = "") -> dict:
        full_name = (full_name or "").strip()
        phone = normalize_phone(phone)
        email = (email or "").strip().lower()
        vehicle_plate = (vehicle_plate or "").strip().upper()

        if len(full_name) < 2:
            raise AppError("Vui lòng nhập họ tên", 400, "INVALID_NAME")
        if not PHONE_RE.match(phone):
            raise AppError("Số điện thoại không hợp lệ (10 số, bắt đầu bằng 0)", 400, "INVALID_PHONE")
        if not EMAIL_RE.match(email):
            raise AppError("Địa chỉ Gmail/email không hợp lệ", 400, "INVALID_EMAIL")
        if len(password or "") < 6:
            raise AppError("Mật khẩu phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD")
        if self.user_repo.phone_taken(phone):
            raise AppError("Số điện thoại đã được đăng ký", 409, "PHONE_TAKEN")
        if self.user_repo.email_taken(email):
            raise AppError("Gmail/email đã được đăng ký", 409, "EMAIL_TAKEN")

        self.user_repo.create_rider(
            full_name=full_name,
            phone=phone,
            email=email,
            password_hash=hash_password(password),
            vehicle_plate=vehicle_plate,
            welcome_bonus_vnd=WELCOME_BONUS_VND,
        )
        user = self.user_repo.get_by_identifier(phone)
        session = self._session(user, "PASSWORD")
        session["welcome_bonus_vnd"] = WELCOME_BONUS_VND
        return session

    def guest(self) -> dict:
        """Tạo nhanh tài khoản khách DÙNG THỬ riêng (tặng ví + 1 pin) và đăng nhập luôn — mỗi người thử có dữ liệu riêng."""
        phone = ""
        for _ in range(30):
            phone = "09" + "".join(secrets.choice("0123456789") for _ in range(8))
            if not self.user_repo.phone_taken(phone):
                break
        n = secrets.randbelow(9000) + 1000
        session = self.register(
            f"Khách dùng thử #{n}", phone, f"guest{n}{secrets.token_hex(2)}@demo.local",
            secrets.token_urlsafe(9), f"29TEST-{n}",
        )
        session["guest"] = True
        return session

    def change_password(self, user: dict, old_password: str, new_password: str) -> None:
        full = self.user_repo.get_by_username(user["username"])
        if not full or not verify_password(old_password or "", full["password_hash"]):
            raise AppError("Mật khẩu hiện tại không đúng", 400, "INVALID_PASSWORD")
        if len(new_password or "") < 6:
            raise AppError("Mật khẩu mới phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD")
        self.user_repo.update_password_hash(user["id"], hash_password(new_password))

    def update_profile(self, user: dict, payload: dict) -> dict:
        full_name = str(payload.get("full_name", user["full_name"])).strip()
        phone = normalize_phone(str(payload.get("phone", user["phone"])))
        email = str(payload.get("email", user.get("email") or "")).strip().lower()
        plate = str(payload.get("vehicle_plate", user["vehicle_plate"])).strip().upper()
        if len(full_name) < 2:
            raise AppError("Vui lòng nhập họ tên", 400, "INVALID_NAME")
        if phone and not PHONE_RE.match(phone):
            raise AppError("Số điện thoại không hợp lệ", 400, "INVALID_PHONE")
        if email and not EMAIL_RE.match(email):
            raise AppError("Gmail/email không hợp lệ", 400, "INVALID_EMAIL")
        if phone and self.user_repo.phone_taken(phone, exclude_user_id=user["id"]):
            raise AppError("Số điện thoại đã thuộc về tài khoản khác", 409, "PHONE_TAKEN")
        if email and self.user_repo.email_taken(email, exclude_user_id=user["id"]):
            raise AppError("Gmail/email đã thuộc về tài khoản khác", 409, "EMAIL_TAKEN")
        return self.user_repo.update_profile(user["id"], full_name, phone, email, plate)

    # ------------------------------------------------------------- SMS OTP
    def request_otp(self, phone: str) -> dict:
        p = normalize_phone(phone)
        if not PHONE_RE.match(p):
            raise AppError("Số điện thoại không hợp lệ", 400, "INVALID_PHONE")
        user = self.user_repo.get_by_identifier(p)
        if not user or user["phone"] != p:
            raise AppError("Số điện thoại chưa đăng ký tài khoản", 404, "PHONE_NOT_FOUND")

        now = time.time()
        with self._otp_lock:
            prev = self._otp_store.get(p)
            if prev and now - prev["sent_at"] < OTP_RESEND_COOLDOWN_SECONDS:
                wait = int(OTP_RESEND_COOLDOWN_SECONDS - (now - prev["sent_at"])) + 1
                raise AppError(f"Vui lòng đợi {wait} giây để gửi lại mã", 429, "OTP_COOLDOWN")
            code = f"{secrets.randbelow(1_000_000):06d}"
            self._otp_store[p] = {"code": code, "exp": now + OTP_TTL_SECONDS, "attempts": 0, "sent_at": now}

        return {
            "sent": True,
            "masked_phone": p[:3] + "****" + p[-3:],
            "expires_in_seconds": OTP_TTL_SECONDS,
            "resend_after_seconds": OTP_RESEND_COOLDOWN_SECONDS,
            # Môi trường demo: cổng SMS được mô phỏng nên trả mã về để hiển thị trên App.
            "demo_otp": code,
        }

    def verify_otp(self, phone: str, otp: str) -> dict:
        p = normalize_phone(phone)
        with self._otp_lock:
            entry = self._otp_store.get(p)
            if not entry or entry["exp"] < time.time():
                self._otp_store.pop(p, None)
                raise AppError("Mã OTP đã hết hạn, vui lòng gửi lại", 400, "OTP_EXPIRED")
            entry["attempts"] += 1
            if entry["attempts"] > OTP_MAX_ATTEMPTS:
                self._otp_store.pop(p, None)
                raise AppError("Nhập sai quá nhiều lần, vui lòng gửi lại mã", 429, "OTP_LOCKED")
            if not hmac.compare_digest(entry["code"], str(otp or "").strip()):
                raise AppError("Mã OTP không đúng", 400, "OTP_INVALID")
            self._otp_store.pop(p, None)
        user = self.user_repo.get_by_identifier(p)
        return self._session(user, "SMS_OTP")

    # ------------------------------------------------- Biometric (vân tay)
    @staticmethod
    def _hash_secret(secret: str) -> str:
        return hashlib.sha256(secret.encode("utf-8")).hexdigest()

    def enroll_biometric(self, user: dict, credential_id: str, device_name: str, method: str) -> dict:
        """Gắn thiết bị đã xác thực sinh trắc học với tài khoản.

        Thiết bị nhận về một `device_secret` ngẫu nhiên. App chỉ gửi lại secret này sau khi
        người dùng quét vân tay / Touch ID / Windows Hello thành công trên chính thiết bị đó.
        """
        credential_id = (credential_id or "").strip()
        method = (method or "WEBAUTHN").upper()
        if len(credential_id) < 8:
            raise AppError("Mã thiết bị sinh trắc học không hợp lệ", 400, "INVALID_CREDENTIAL")
        if method not in ("WEBAUTHN", "SIMULATED"):
            raise AppError("Phương thức sinh trắc học không hợp lệ", 400, "INVALID_METHOD")
        device_secret = secrets.token_urlsafe(32)
        rec = self.user_repo.add_biometric(
            user_id=user["id"],
            credential_id=credential_id,
            device_name=(device_name or "Thiết bị không tên")[:80],
            method=method,
            secret_hash=self._hash_secret(device_secret),
        )
        rec.pop("secret_hash", None)
        return {"device_secret": device_secret, "credential": rec}

    def biometric_login(self, credential_id: str, device_secret: str) -> dict:
        rec = self.user_repo.get_biometric((credential_id or "").strip())
        if not rec or not hmac.compare_digest(rec["secret_hash"], self._hash_secret(device_secret or "")):
            raise AppError(
                "Thiết bị chưa được bật đăng nhập vân tay hoặc đã bị thu hồi. Vui lòng đăng nhập bằng mật khẩu.",
                401,
                "BIOMETRIC_REVOKED",
            )
        user = self.user_repo.get_by_id(rec["user_id"])
        if not user:
            raise AppError("Tài khoản không tồn tại", 401, "UNAUTHORIZED")
        self.user_repo.touch_biometric(rec["credential_id"])
        return self._session(user, "BIOMETRIC")

    def list_biometric(self, user: dict) -> list[dict]:
        return self.user_repo.list_biometric(user["id"])

    def disable_biometric(self, user: dict, credential_id: str | None = None) -> int:
        return self.user_repo.delete_biometric(user["id"], credential_id or None)

    # --------------------------------------------------------- QR & RFID
    def issue_qr_token(self, user_id: int, station_code: str) -> dict:
        now = int(time.time())
        exp = now + QR_TOKEN_TTL_SECONDS
        signed = self._sign_payload(
            {"typ": "SWAP_QR", "sub": user_id, "stn": station_code, "nonce": secrets.token_hex(4),
             "iat": now, "exp": exp}
        )
        return {
            "qr_token": f"SWAPQR-{signed}",
            "station_code": station_code,
            "expires_in_seconds": QR_TOKEN_TTL_SECONDS,
            "expires_at_epoch": exp,
        }

    def verify_qr_token(self, qr_token: str, expected_user_id: int, expected_station_code: str) -> dict:
        if not qr_token or not qr_token.startswith("SWAPQR-"):
            raise AppError("Mã QR không đúng định dạng SWAPQR", 400, "INVALID_QR_TOKEN")
        try:
            payload = self._verify_signed_payload(qr_token[len("SWAPQR-"):])
        except AppError as exc:
            raise AppError(f"Mã QR không hợp lệ hoặc đã hết hạn: {exc.message}", 400, "INVALID_QR_TOKEN") from exc
        if payload.get("typ") != "SWAP_QR":
            raise AppError("Mã QR không phải loại dùng để đổi pin", 400, "INVALID_QR_TOKEN")
        if int(payload.get("sub", -1)) != expected_user_id:
            raise AppError("Mã QR không thuộc về tài khoản hiện tại", 403, "QR_USER_MISMATCH")
        if payload.get("stn") != expected_station_code:
            raise AppError(
                f"Mã QR cấp cho trạm {payload.get('stn')}, không khớp trạm {expected_station_code}",
                400,
                "QR_STATION_MISMATCH",
            )
        return payload

    def lookup_rfid(self, rfid_uid: str) -> dict:
        user = self.user_repo.get_by_rfid(rfid_uid)
        if not user:
            raise AppError(f"Thẻ RFID '{rfid_uid}' chưa được đăng ký", 404, "RFID_NOT_FOUND")
        return user
