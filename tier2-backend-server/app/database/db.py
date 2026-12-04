"""Thread-safe SQLite database connection manager, schema initialization, and seed data."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from config import (
    DB_PATH,
    DEFAULT_BATTERY_CAPACITY_WH,
    DEFAULT_PRICE_PER_KWH_VND,
    DEFAULT_SWAP_BASE_FEE_VND,
)


PBKDF2_ITERATIONS = int(os.environ.get("SMARTSWAP_PBKDF2_ITER", "120000"))


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${actual_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, salt, expected_digest = stored_hash.split("$", 2)
    except ValueError:
        return False
    if scheme != "pbkdf2_sha256":
        return False
    actual = hash_password(password, salt=salt)
    return hmac.compare_digest(actual, f"{scheme}${salt}${expected_digest}")


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'RIDER')),
    rfid_uid TEXT UNIQUE,
    email TEXT,
    phone TEXT NOT NULL DEFAULT '',
    vehicle_plate TEXT NOT NULL DEFAULT '',
    wallet_balance_vnd INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    lat REAL NOT NULL DEFAULT 21.0,
    lng REAL NOT NULL DEFAULT 105.8,
    api_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ONLINE',
    cabinet_temp_c REAL NOT NULL DEFAULT 28.0,
    smoke_ppm REAL NOT NULL DEFAULT 18.0,
    fan_on INTEGER NOT NULL DEFAULT 0,
    fire_suppression_on INTEGER NOT NULL DEFAULT 0,
    buzzer_on INTEGER NOT NULL DEFAULT 0,
    max_charge_current_a REAL NOT NULL DEFAULT 14.0,
    last_seen_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS batteries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    battery_uid TEXT NOT NULL UNIQUE,
    model_code TEXT NOT NULL DEFAULT 'LFP-60V30Ah',
    capacity_wh REAL NOT NULL DEFAULT 1800.0,
    nominal_voltage_v REAL NOT NULL DEFAULT 60.0,
    soc REAL NOT NULL DEFAULT 100.0,
    soh REAL NOT NULL DEFAULT 98.0,
    voltage_v REAL NOT NULL DEFAULT 66.2,
    current_a REAL NOT NULL DEFAULT 0.0,
    temp_c REAL NOT NULL DEFAULT 29.0,
    cell_delta_mv REAL NOT NULL DEFAULT 12.0,
    cycle_count INTEGER NOT NULL DEFAULT 42,
    bms_status TEXT NOT NULL DEFAULT 'OK',
    holder_type TEXT NOT NULL CHECK (holder_type IN ('SLOT', 'USER', 'STOCK')),
    holder_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    slot_number INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'EMPTY',
    lock_engaged INTEGER NOT NULL DEFAULT 1,
    door_closed INTEGER NOT NULL DEFAULT 1,
    charger_on INTEGER NOT NULL DEFAULT 0,
    slot_temp_c REAL NOT NULL DEFAULT 28.0,
    battery_id INTEGER UNIQUE REFERENCES batteries(id) ON DELETE SET NULL,
    reserved_for_session_id INTEGER,
    updated_at TEXT NOT NULL,
    UNIQUE(station_id, slot_number)
);

CREATE TABLE IF NOT EXISTS bms_telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    slot_id INTEGER REFERENCES slots(id) ON DELETE SET NULL,
    battery_id INTEGER REFERENCES batteries(id) ON DELETE SET NULL,
    cabinet_temp_c REAL NOT NULL,
    smoke_ppm REAL NOT NULL,
    slot_temp_c REAL,
    soc REAL,
    soh REAL,
    voltage_v REAL,
    current_a REAL,
    cell_delta_mv REAL,
    recorded_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_bms_telemetry_station_time
    ON bms_telemetry(station_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS swap_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_code TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    auth_method TEXT NOT NULL CHECK (auth_method IN ('QR', 'RFID')),
    qr_token TEXT,
    state TEXT NOT NULL,
    return_slot_id INTEGER REFERENCES slots(id) ON DELETE SET NULL,
    dispense_slot_id INTEGER REFERENCES slots(id) ON DELETE SET NULL,
    returned_battery_id INTEGER REFERENCES batteries(id) ON DELETE SET NULL,
    dispensed_battery_id INTEGER REFERENCES batteries(id) ON DELETE SET NULL,
    return_soc REAL,
    dispense_soc REAL,
    energy_delta_wh REAL NOT NULL DEFAULT 0.0,
    fee_vnd INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_code TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL,
    tx_type TEXT NOT NULL CHECK (tx_type IN ('SWAP_PAYMENT', 'TOPUP', 'REFUND')),
    amount_vnd INTEGER NOT NULL,
    balance_after_vnd INTEGER NOT NULL,
    payment_method TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS safety_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL UNIQUE REFERENCES stations(id) ON DELETE CASCADE,
    max_temp_warn REAL NOT NULL DEFAULT 48.0,
    max_temp_crit REAL NOT NULL DEFAULT 60.0,
    max_smoke_warn REAL NOT NULL DEFAULT 200.0,
    max_smoke_crit REAL NOT NULL DEFAULT 380.0,
    min_soh_healthy REAL NOT NULL DEFAULT 75.0,
    max_cell_delta_mv REAL NOT NULL DEFAULT 120.0,
    min_soc_ready REAL NOT NULL DEFAULT 80.0,
    swap_base_fee_vnd INTEGER NOT NULL DEFAULT 10000,
    price_per_kwh_vnd INTEGER NOT NULL DEFAULT 5000,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    slot_id INTEGER REFERENCES slots(id) ON DELETE SET NULL,
    battery_id INTEGER REFERENCES batteries(id) ON DELETE SET NULL,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('WARNING', 'CRITICAL')),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'ACKNOWLEDGED', 'RESOLVED')),
    message TEXT NOT NULL,
    metric_value REAL,
    threshold_value REAL,
    acknowledged_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    acknowledged_at TEXT,
    resolved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    resolved_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS commands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    slot_number INTEGER,
    command_type TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'ACKED', 'FAILED')),
    issued_by TEXT NOT NULL DEFAULT 'SYSTEM',
    ack_detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    acked_at TEXT
);

CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    playbook_id TEXT NOT NULL,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    slot_number INTEGER,
    alert_id INTEGER,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'RESOLVED')),
    auto_mode INTEGER NOT NULL DEFAULT 0,
    steps_json TEXT NOT NULL,
    log_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    category TEXT NOT NULL DEFAULT 'general',
    comment TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_code TEXT,
    level TEXT NOT NULL DEFAULT 'info',
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'ADMIN',
    incident_id INTEGER,
    active INTEGER NOT NULL DEFAULT 1,
    created_by TEXT NOT NULL DEFAULT 'SYSTEM',
    created_at TEXT NOT NULL,
    ended_at TEXT
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS biometric_credentials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    credential_id TEXT NOT NULL UNIQUE,
    device_name TEXT NOT NULL,
    method TEXT NOT NULL DEFAULT 'WEBAUTHN' CHECK (method IN ('WEBAUTHN', 'SIMULATED')),
    secret_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_used_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    actor_username TEXT NOT NULL DEFAULT 'SYSTEM',
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    detail_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS promos (
    code TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    promo_type TEXT NOT NULL CHECK (promo_type IN ('fixed', 'pct')),
    value INTEGER NOT NULL,
    max_discount_vnd INTEGER NOT NULL,
    tag TEXT NOT NULL DEFAULT 'Mới',
    builtin INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_loyalty (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


DEMO_EMAILS = {
    "admin": "admin@gmail.com",
    "rider01": "khoa.nguyen@gmail.com",
    "rider02": "ha.tran@gmail.com",
}


class Database:
    """Thread-safe SQLite database wrapper with WAL mode and auto-seeding."""

    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            isolation_level=None,
        )
        self.conn.row_factory = sqlite3.Row
        with self.lock:
            if os.environ.get("SMARTSWAP_NO_WAL") != "1":
                self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute("PRAGMA foreign_keys=ON;")
            self.conn.execute("PRAGMA synchronous=NORMAL;")
            self._init_schema()
            self._migrate_schema()
            self._seed_initial_data()
            self._seed_default_promos()
            self._backfill_demo_emails()
            self._migrate_admin_credentials()

    def _seed_default_promos(self) -> None:
        """Seed built-in loyalty/campaign promo codes cleanly (idempotent)."""
        now = utc_now_iso()
        defaults = [
            ("CHAOBAN", "Chào bạn mới — Giảm 10.000đ", "Áp dụng cho mọi lượt đổi pin tại tất cả trạm SmartSwapEV", "fixed", 10000, 10000, "Mới", 1, now),
            ("XANH2026", "Sống xanh 2026 — Giảm 20%", "Giảm 20% (tối đa 15.000đ) · Tri ân khách hàng sử dụng năng lượng sạch", "pct", 20, 15000, "Hot", 1, now),
            ("TRIAN50", "Tri ân đặc biệt — Giảm 50%", "Giảm 50% (tối đa 20.000đ) cho lần đổi pin tiếp theo", "pct", 50, 20000, "VIP", 1, now),
            ("GIOCAO", "Khung giờ vàng — Giảm 8.000đ", "Ưu đãi cố định 8.000đ khi đổi pin giờ trưa hoặc tối", "fixed", 8000, 8000, "Ngày", 1, now),
        ]
        with self.lock:
            self.conn.executemany(
                """
                INSERT OR IGNORE INTO promos (
                    code, title, description, promo_type, value, max_discount_vnd, tag, builtin, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                defaults,
            )

    def _migrate_admin_credentials(self) -> None:
        """Tài khoản Admin mặc định: admin@gmail.com / admin (nâng cấp CSDL cũ + cho phép đặt mật khẩu qua biến môi trường)."""
        with self.lock:
            row = self.conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
            if not row:
                return
            if row["email"] in (None, "", "admin@smartswapev.vn"):
                self.conn.execute("UPDATE users SET email = 'admin@gmail.com' WHERE id = ?", (row["id"],))
            if verify_password("admin123", row["password_hash"]):
                self.conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?", (hash_password("admin"), row["id"])
                )
            env_pw = os.environ.get("SMARTSWAP_ADMIN_PASSWORD")
            if env_pw:
                self.conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(env_pw), row["id"])
                )
    def close(self) -> None:
        with self.lock:
            self.conn.close()

    def _init_schema(self) -> None:
        with self.lock:
            self.conn.executescript(SCHEMA_SQL)

    def _migrate_schema(self) -> None:
        """Nâng cấp CSDL cũ: thêm cột email và chỉ mục duy nhất cho SĐT/Gmail."""
        with self.lock:
            cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(users)").fetchall()}
            if "email" not in cols:
                self.conn.execute("ALTER TABLE users ADD COLUMN email TEXT")
            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email "
                "ON users(LOWER(email)) WHERE email IS NOT NULL AND email <> ''"
            )
            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone ON users(phone) WHERE phone <> ''"
            )
            stn_cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(stations)").fetchall()}
            if "max_charge_current_a" not in stn_cols:
                self.conn.execute(
                    "ALTER TABLE stations ADD COLUMN max_charge_current_a REAL NOT NULL DEFAULT 14.0"
                )

    def _backfill_demo_emails(self) -> None:
        with self.lock:
            for username, email in DEMO_EMAILS.items():
                self.conn.execute(
                    "UPDATE users SET email = ? WHERE username = ? AND (email IS NULL OR email = '')",
                    (email, username),
                )

    def _seed_initial_data(self) -> None:
        with self.lock:
            existing_users = self.conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
            if existing_users > 0:
                return

            now = utc_now_iso()
            self.conn.execute("BEGIN")
            try:
                # 1. Seed users
                users_seed = [
                    (
                        "admin",
                        hash_password("admin"),
                        "Quản trị viên Hệ thống",
                        "ADMIN",
                        "RFID-ADM-0001",
                        "0901000001",
                        "29A-000.01",
                        500000,
                        now,
                    ),
                    (
                        "rider01",
                        hash_password("rider123"),
                        "Nguyễn Minh Khoa",
                        "RIDER",
                        "A1B2C3D4",
                        "0912345678",
                        "29MD1-568.79",
                        250000,
                        now,
                    ),
                    (
                        "rider02",
                        hash_password("rider123"),
                        "Trần Thu Hà",
                        "RIDER",
                        "E5F60718",
                        "0987654321",
                        "29MD2-123.45",
                        120000,
                        now,
                    ),
                ]
                self.conn.executemany(
                    """
                    INSERT INTO users (
                        username, password_hash, full_name, role, rfid_uid,
                        phone, vehicle_plate, wallet_balance_vnd, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    users_seed,
                )

                rider01_id = self.conn.execute(
                    "SELECT id FROM users WHERE username = 'rider01'"
                ).fetchone()["id"]
                rider02_id = self.conn.execute(
                    "SELECT id FROM users WHERE username = 'rider02'"
                ).fetchone()["id"]

                # 2. Seed stations
                stations_seed = [
                    (
                        "STN-HUST-01",
                        "Trạm Đổi Pin Bách Khoa — Cổng Parabol",
                        "Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội",
                        21.0070,
                        105.8431,
                        "KEY-HUST-01",
                        "ONLINE",
                        29.2,
                        18.0,
                        0,
                        0,
                        0,
                        now,
                        now,
                    ),
                    (
                        "STN-CG-02",
                        "Trạm Đổi Pin Cầu Giấy — Xuân Thủy",
                        "144 Xuân Thủy, Cầu Giấy, Hà Nội",
                        21.0368,
                        105.7826,
                        "KEY-CG-02",
                        "ONLINE",
                        28.5,
                        16.0,
                        0,
                        0,
                        0,
                        now,
                        now,
                    ),
                ]
                self.conn.executemany(
                    """
                    INSERT INTO stations (
                        station_code, name, address, lat, lng, api_key, status,
                        cabinet_temp_c, smoke_ppm, fan_on, fire_suppression_on, buzzer_on,
                        last_seen_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    stations_seed,
                )

                station_rows = {
                    row["station_code"]: row["id"]
                    for row in self.conn.execute("SELECT id, station_code FROM stations").fetchall()
                }

                # 3. Seed safety rules per station
                for stn_id in station_rows.values():
                    self.conn.execute(
                        """
                        INSERT INTO safety_rules (
                            station_id, max_temp_warn, max_temp_crit,
                            max_smoke_warn, max_smoke_crit, min_soh_healthy,
                            max_cell_delta_mv, min_soc_ready,
                            swap_base_fee_vnd, price_per_kwh_vnd, updated_at
                        ) VALUES (?, 48.0, 60.0, 200.0, 380.0, 75.0, 120.0, 80.0, ?, ?, ?)
                        """,
                        (stn_id, DEFAULT_SWAP_BASE_FEE_VND, DEFAULT_PRICE_PER_KWH_VND, now),
                    )

                # 4. Seed 12 batteries (001..010 fleet + 011, 012 held by riders)
                # STN-HUST-01: slots 1,2,3,4,6 occupied; slot 5 EMPTY
                # STN-CG-02: slots 1,2,3,4 occupied; slots 5,6 EMPTY
                # BAT-LFP-010 held in STOCK (spare reserve pack)
                batteries_seed = [
                    ("BAT-LFP-001", 98.0, 98.0, 67.1, 0.0, 29.0, 10.0, 34, "OK", "SLOT", None),
                    ("BAT-LFP-002", 95.0, 97.0, 66.8, 0.0, 29.4, 12.0, 41, "OK", "SLOT", None),
                    ("BAT-LFP-003", 92.0, 96.0, 66.5, 0.0, 30.1, 14.0, 56, "OK", "SLOT", None),
                    ("BAT-LFP-004", 74.0, 95.0, 64.9, 12.5, 34.2, 16.0, 62, "OK", "SLOT", None),
                    ("BAT-LFP-005", 66.0, 97.0, 64.2, 14.0, 35.0, 15.0, 29, "OK", "SLOT", None),
                    ("BAT-LFP-006", 100.0, 99.0, 67.3, 0.0, 28.4, 9.0, 19, "OK", "SLOT", None),
                    ("BAT-LFP-007", 94.0, 96.0, 66.7, 0.0, 29.1, 13.0, 48, "OK", "SLOT", None),
                    ("BAT-LFP-008", 78.0, 95.0, 65.1, 11.8, 33.8, 17.0, 70, "OK", "SLOT", None),
                    ("BAT-LFP-009", 68.0, 94.0, 64.4, 13.5, 34.6, 18.0, 81, "OK", "SLOT", None),
                    ("BAT-LFP-010", 96.0, 98.0, 66.9, 0.0, 27.5, 11.0, 25, "OK", "STOCK", None),
                    ("BAT-LFP-011", 18.0, 96.0, 59.8, 0.0, 31.0, 19.0, 65, "OK", "USER", rider01_id),
                    ("BAT-LFP-012", 24.0, 94.0, 60.4, 0.0, 30.5, 21.0, 74, "OK", "USER", rider02_id),
                ]
                for b in batteries_seed:
                    self.conn.execute(
                        """
                        INSERT INTO batteries (
                            battery_uid, model_code, capacity_wh, nominal_voltage_v,
                            soc, soh, voltage_v, current_a, temp_c, cell_delta_mv,
                            cycle_count, bms_status, holder_type, holder_user_id, updated_at
                        ) VALUES (?, 'LFP-60V30Ah', ?, 60.0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (b[0], DEFAULT_BATTERY_CAPACITY_WH, *b[1:], now),
                    )

                bat_ids = {
                    row["battery_uid"]: row["id"]
                    for row in self.conn.execute("SELECT id, battery_uid FROM batteries").fetchall()
                }

                # 5. Seed 6 slots for each station
                hust_slots = {
                    1: ("READY", 0, 29.0, "BAT-LFP-001"),
                    2: ("READY", 0, 29.4, "BAT-LFP-002"),
                    3: ("READY", 0, 30.1, "BAT-LFP-003"),
                    4: ("CHARGING", 1, 34.2, "BAT-LFP-004"),
                    5: ("EMPTY", 0, 27.5, None),
                    6: ("CHARGING", 1, 35.0, "BAT-LFP-005"),
                }
                cg_slots = {
                    1: ("READY", 0, 28.4, "BAT-LFP-006"),
                    2: ("READY", 0, 29.1, "BAT-LFP-007"),
                    3: ("CHARGING", 1, 33.8, "BAT-LFP-008"),
                    4: ("CHARGING", 1, 34.6, "BAT-LFP-009"),
                    5: ("EMPTY", 0, 27.2, None),
                    6: ("EMPTY", 0, 27.0, None),
                }
                for stn_code, layout in (("STN-HUST-01", hust_slots), ("STN-CG-02", cg_slots)):
                    stn_id = station_rows[stn_code]
                    for slot_num in range(1, 7):
                        status, charger_on, temp_c, bat_uid = layout[slot_num]
                        bat_id = bat_ids[bat_uid] if bat_uid else None
                        self.conn.execute(
                            """
                            INSERT INTO slots (
                                station_id, slot_number, status, lock_engaged, door_closed,
                                charger_on, slot_temp_c, battery_id, updated_at
                            ) VALUES (?, ?, ?, 1, 1, ?, ?, ?, ?)
                            """,
                            (stn_id, slot_num, status, charger_on, temp_c, bat_id, now),
                        )

                # 6. Seed initial wallet welcome/topup history for riders
                self.conn.execute(
                    """
                    INSERT INTO transactions (
                        tx_code, user_id, swap_session_id, tx_type, amount_vnd,
                        balance_after_vnd, payment_method, description, created_at
                    ) VALUES (?, ?, NULL, 'TOPUP', 250000, 250000, 'MOMO_QR',
                              'Nạp ví khởi tạo tài khoản SmartSwapEV', ?)
                    """,
                    ("TX-SEED-001", rider01_id, now),
                )
                self.conn.execute(
                    """
                    INSERT INTO transactions (
                        tx_code, user_id, swap_session_id, tx_type, amount_vnd,
                        balance_after_vnd, payment_method, description, created_at
                    ) VALUES (?, ?, NULL, 'TOPUP', 120000, 120000, 'BANK_TRANSFER',
                              'Nạp ví khởi tạo tài khoản SmartSwapEV', ?)
                    """,
                    ("TX-SEED-002", rider02_id, now),
                )

                self.conn.execute(
                    """
                    INSERT INTO audit_logs (
                        actor_user_id, actor_username, action, target_type, target_id,
                        detail_json, created_at
                    ) VALUES (NULL, 'SYSTEM', 'SEED_DATABASE', 'SYSTEM', 'INIT',
                              '{"stations":2,"slots":12,"batteries":12}', ?)
                    """,
                    (now,),
                )
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise
