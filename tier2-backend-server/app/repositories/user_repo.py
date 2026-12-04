"""User, wallet and biometric-credential data access repository."""

from __future__ import annotations

import json
import re
import secrets

from app.database.db import Database, utc_now_iso
from config import DEFAULT_BATTERY_CAPACITY_WH


def normalize_phone(raw: str | None) -> str:
    """Chuẩn hóa SĐT Việt Nam: '+84 912 345 678' -> '0912345678'."""
    s = re.sub(r"[\s.\-()]", "", raw or "")
    if s.startswith("+84"):
        s = "0" + s[3:]
    elif s.startswith("84") and len(s) == 11:
        s = "0" + s[2:]
    return s


class UserRepository:
    """Repository for users, rider wallets and biometric device credentials."""

    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _public_user(row) -> dict | None:
        if not row:
            return None
        d = dict(row)
        d.pop("password_hash", None)
        return d

    # ---------- Lookup ----------
    def get_by_username(self, username: str) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            return dict(row) if row else None

    def get_by_identifier(self, identifier: str) -> dict | None:
        """Tìm tài khoản theo tên đăng nhập, Gmail/email hoặc số điện thoại (kèm password_hash)."""
        ident = (identifier or "").strip()
        if not ident:
            return None
        phone = normalize_phone(ident) or "\x00"
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT * FROM users
                WHERE username = ? OR LOWER(email) = LOWER(?) OR phone = ?
                LIMIT 1
                """,
                (ident, ident, phone),
            ).fetchone()
            return dict(row) if row else None

    def get_by_id(self, user_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._public_user(row)

    def get_by_rfid(self, rfid_uid: str) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM users WHERE UPPER(rfid_uid) = UPPER(?)", (rfid_uid.strip(),)
            ).fetchone()
            return self._public_user(row)

    def phone_taken(self, phone: str, exclude_user_id: int | None = None) -> bool:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT id FROM users WHERE phone = ? AND id != ?", (phone, exclude_user_id or -1)
            ).fetchone()
            return row is not None

    def email_taken(self, email: str, exclude_user_id: int | None = None) -> bool:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = LOWER(?) AND id != ?",
                (email, exclude_user_id or -1),
            ).fetchone()
            return row is not None

    # ---------- Mutations ----------
    def update_wallet_balance(self, user_id: int, new_balance_vnd: int) -> None:
        with self.db.lock:
            self.db.conn.execute(
                "UPDATE users SET wallet_balance_vnd = ? WHERE id = ?", (new_balance_vnd, user_id)
            )

    def update_password_hash(self, user_id: int, password_hash: str) -> None:
        with self.db.lock:
            self.db.conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))

    def update_profile(self, user_id: int, full_name: str, phone: str, email: str, vehicle_plate: str) -> dict:
        with self.db.lock:
            self.db.conn.execute(
                "UPDATE users SET full_name = ?, phone = ?, email = ?, vehicle_plate = ? WHERE id = ?",
                (full_name, phone, email, vehicle_plate, user_id),
            )
            return self.get_by_id(user_id)

    def create_rider(
        self,
        full_name: str,
        phone: str,
        email: str,
        password_hash: str,
        vehicle_plate: str,
        welcome_bonus_vnd: int,
    ) -> dict:
        """Tạo tài khoản RIDER mới + đăng ký 1 viên pin thuê bao gắn trên xe + tặng tiền chào mừng."""
        now = utc_now_iso()
        with self.db.lock:
            self.db.conn.execute("BEGIN")
            try:
                rfid_uid = secrets.token_hex(4).upper()
                cur = self.db.conn.execute(
                    """
                    INSERT INTO users (
                        username, password_hash, full_name, role, rfid_uid, email,
                        phone, vehicle_plate, wallet_balance_vnd, created_at
                    ) VALUES (?, ?, ?, 'RIDER', ?, ?, ?, ?, ?, ?)
                    """,
                    (phone, password_hash, full_name, rfid_uid, email, phone, vehicle_plate,
                     welcome_bonus_vnd, now),
                )
                user_id = cur.lastrowid

                count = self.db.conn.execute("SELECT COUNT(*) AS c FROM batteries").fetchone()["c"]
                seq = count + 1
                while self.db.conn.execute(
                    "SELECT 1 FROM batteries WHERE battery_uid = ?", (f"BAT-LFP-{seq:03d}",)
                ).fetchone():
                    seq += 1
                self.db.conn.execute(
                    """
                    INSERT INTO batteries (
                        battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh,
                        voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status,
                        holder_type, holder_user_id, updated_at
                    ) VALUES (?, 'LFP-60V30Ah', ?, 60.0, 35.0, 97.0, 61.5, 0.0, 30.0, 15.0, 12,
                              'OK', 'USER', ?, ?)
                    """,
                    (f"BAT-LFP-{seq:03d}", DEFAULT_BATTERY_CAPACITY_WH, user_id, now),
                )

                if welcome_bonus_vnd > 0:
                    self.db.conn.execute(
                        """
                        INSERT INTO transactions (
                            tx_code, user_id, swap_session_id, tx_type, amount_vnd,
                            balance_after_vnd, payment_method, description, created_at
                        ) VALUES (?, ?, NULL, 'TOPUP', ?, ?, 'WELCOME_BONUS',
                                  'Quà tặng chào mừng thành viên mới SmartSwapEV', ?)
                        """,
                        (f"TX-{secrets.token_hex(4).upper()}", user_id, welcome_bonus_vnd,
                         welcome_bonus_vnd, now),
                    )

                self.db.conn.execute(
                    """
                    INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type,
                                            target_id, detail_json, created_at)
                    VALUES (?, ?, 'USER_REGISTERED', 'USER', ?, ?, ?)
                    """,
                    (user_id, phone, phone, json.dumps({"email": email, "plate": vehicle_plate}), now),
                )
                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise
        return self.get_by_id(user_id)

    # ---------- Biometric credentials ----------
    def add_biometric(self, user_id: int, credential_id: str, device_name: str, method: str,
                      secret_hash: str) -> dict:
        with self.db.lock:
            self.db.conn.execute("DELETE FROM biometric_credentials WHERE credential_id = ?", (credential_id,))
            cur = self.db.conn.execute(
                """
                INSERT INTO biometric_credentials (user_id, credential_id, device_name, method,
                                                   secret_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, credential_id, device_name, method, secret_hash, utc_now_iso()),
            )
            row = self.db.conn.execute(
                "SELECT * FROM biometric_credentials WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
            return dict(row)

    def get_biometric(self, credential_id: str) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM biometric_credentials WHERE credential_id = ?", (credential_id,)
            ).fetchone()
            return dict(row) if row else None

    def touch_biometric(self, credential_id: str) -> None:
        with self.db.lock:
            self.db.conn.execute(
                "UPDATE biometric_credentials SET last_used_at = ? WHERE credential_id = ?",
                (utc_now_iso(), credential_id),
            )

    def list_biometric(self, user_id: int) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT id, credential_id, device_name, method, created_at, last_used_at
                FROM biometric_credentials WHERE user_id = ? ORDER BY id DESC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_biometric(self, user_id: int, credential_id: str | None = None) -> int:
        with self.db.lock:
            if credential_id:
                cur = self.db.conn.execute(
                    "DELETE FROM biometric_credentials WHERE user_id = ? AND credential_id = ?",
                    (user_id, credential_id),
                )
            else:
                cur = self.db.conn.execute("DELETE FROM biometric_credentials WHERE user_id = ?", (user_id,))
            return cur.rowcount

    def list_riders_with_stats(self) -> list[dict]:
        """Danh sách khách hàng kèm pin hiện tại, số lượt đổi và tổng chi tiêu (cho Admin)."""
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT u.id, u.username, u.full_name, u.phone, u.email, u.vehicle_plate,
                       u.rfid_uid, u.wallet_balance_vnd, u.created_at,
                       b.battery_uid AS active_battery_uid,
                       b.soc AS active_battery_soc,
                       b.bms_status AS active_battery_bms,
                       COALESCE((
                           SELECT COUNT(*) FROM swap_sessions sw
                           WHERE sw.user_id = u.id AND sw.state = 'COMPLETED'
                       ), 0) AS completed_swaps,
                       COALESCE((
                           SELECT SUM(sw.fee_vnd) FROM swap_sessions sw
                           WHERE sw.user_id = u.id AND sw.state = 'COMPLETED'
                       ), 0) AS total_spent_vnd
                FROM users u
                LEFT JOIN batteries b ON b.holder_user_id = u.id AND b.holder_type = 'USER'
                WHERE u.role = 'RIDER'
                ORDER BY u.id ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]
