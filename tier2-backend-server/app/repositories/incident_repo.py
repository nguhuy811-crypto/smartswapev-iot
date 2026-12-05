"""Incident (sự cố) & app settings data access repository."""

from __future__ import annotations

import json

from app.database.db import Database, utc_now_iso

_SELECT = """
    SELECT i.*, s.station_code
    FROM incidents i JOIN stations s ON i.station_id = s.id
"""


class IncidentRepository:
    """Lưu các sự cố đang xử lý: checklist bước giải quyết, chế độ tự động, nhật ký."""

    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _row(r) -> dict:
        d = dict(r)
        d["steps"] = json.loads(d.pop("steps_json"))
        d["log"] = json.loads(d.pop("log_json"))
        d["auto_mode"] = bool(d["auto_mode"])
        return d

    def create(self, station_id: int, playbook_id: str, title: str, severity: str,
               slot_number: int | None, alert_id: int | None, steps: list, auto_mode: bool) -> dict:
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO incidents (station_id, playbook_id, title, severity, slot_number,
                                       alert_id, status, auto_mode, steps_json, log_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?, ?, '[]', ?)
                """,
                (station_id, playbook_id, title, severity, slot_number, alert_id,
                 1 if auto_mode else 0, json.dumps(steps, ensure_ascii=False), utc_now_iso()),
            )
            return self.get(cur.lastrowid)

    def get(self, incident_id: int) -> dict | None:
        with self.db.lock:
            r = self.db.conn.execute(_SELECT + " WHERE i.id = ?", (incident_id,)).fetchone()
            return self._row(r) if r else None

    def find_open(self, station_id: int, playbook_id: str, slot_number: int | None) -> dict | None:
        with self.db.lock:
            r = self.db.conn.execute(
                _SELECT + " WHERE i.station_id = ? AND i.playbook_id = ? AND i.status = 'OPEN' "
                "AND COALESCE(i.slot_number, -1) = COALESCE(?, -1) ORDER BY i.id DESC LIMIT 1",
                (station_id, playbook_id, slot_number),
            ).fetchone()
            return self._row(r) if r else None

    def list(self, limit: int = 20) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                _SELECT + " ORDER BY (i.status = 'OPEN') DESC, i.id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [self._row(r) for r in rows]

    def list_open_auto(self) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                _SELECT + " WHERE i.status = 'OPEN' AND i.auto_mode = 1 ORDER BY i.id ASC"
            ).fetchall()
            return [self._row(r) for r in rows]

    def save(self, inc: dict) -> dict:
        with self.db.lock:
            self.db.conn.execute(
                """
                UPDATE incidents
                SET steps_json = ?, log_json = ?, status = ?, auto_mode = ?, resolved_at = ?
                WHERE id = ?
                """,
                (json.dumps(inc["steps"], ensure_ascii=False), json.dumps(inc["log"][-40:], ensure_ascii=False),
                 inc["status"], 1 if inc["auto_mode"] else 0, inc.get("resolved_at"), inc["id"]),
            )
            return self.get(inc["id"])

    # ---- notices (thông báo gửi tới khách hàng) ----
    def create_notice(self, title: str, message: str, level: str = "info", station_code: str | None = None,
                      source: str = "ADMIN", incident_id: int | None = None, created_by: str = "SYSTEM") -> dict:
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO notices (station_code, level, title, message, source, incident_id, active, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (station_code, level, title, message, source, incident_id, created_by, utc_now_iso()),
            )
            return self.get_notice(cur.lastrowid)

    def get_notice(self, notice_id: int) -> dict | None:
        with self.db.lock:
            r = self.db.conn.execute("SELECT * FROM notices WHERE id = ?", (notice_id,)).fetchone()
            return self._notice(r) if r else None

    @staticmethod
    def _notice(r) -> dict:
        d = dict(r)
        d["active"] = bool(d["active"])
        return d

    def list_notices(self, active_only: bool = True, limit: int = 30) -> list[dict]:
        with self.db.lock:
            sql = "SELECT * FROM notices" + (" WHERE active = 1" if active_only else "") + " ORDER BY id DESC LIMIT ?"
            return [self._notice(r) for r in self.db.conn.execute(sql, (limit,)).fetchall()]

    def end_notice(self, notice_id: int) -> dict | None:
        with self.db.lock:
            self.db.conn.execute("UPDATE notices SET active = 0, ended_at = ? WHERE id = ? AND active = 1",
                                 (utc_now_iso(), notice_id))
            return self.get_notice(notice_id)

    def end_notices_for_incident(self, incident_id: int) -> int:
        with self.db.lock:
            cur = self.db.conn.execute("UPDATE notices SET active = 0, ended_at = ? WHERE incident_id = ? AND active = 1",
                                       (utc_now_iso(), incident_id))
            return cur.rowcount

    def end_notices_for_station(
        self, station_code: str, sources: tuple[str, ...] = ("INCIDENT", "SCENARIO")
    ) -> int:
        placeholders = ",".join("?" for _ in sources)
        with self.db.lock:
            cur = self.db.conn.execute(
                f"UPDATE notices SET active = 0, ended_at = ? "
                f"WHERE station_code = ? AND source IN ({placeholders}) AND active = 1",
                (utc_now_iso(), station_code, *sources),
            )
            return cur.rowcount

    # ---- promos (khuyến mãi & tri ân đồng bộ toàn hệ thống) ----
    @staticmethod
    def _promo(r) -> dict:
        return {
            "code": r["code"],
            "title": r["title"],
            "desc": r["description"],
            "type": r["promo_type"],
            "value": int(r["value"]),
            "max": int(r["max_discount_vnd"]),
            "tag": r["tag"],
            "builtin": bool(r["builtin"]),
            "created_at": r["created_at"],
        }

    def list_promos(self) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                "SELECT * FROM promos ORDER BY builtin ASC, created_at DESC"
            ).fetchall()
            return [self._promo(r) for r in rows]

    def get_promo(self, code: str) -> dict | None:
        clean = (code or "").strip().upper()
        if not clean:
            return None
        with self.db.lock:
            r = self.db.conn.execute("SELECT * FROM promos WHERE code = ?", (clean,)).fetchone()
            return self._promo(r) if r else None

    def upsert_promo(
        self,
        code: str,
        title: str,
        desc: str,
        promo_type: str,
        value: int,
        max_val: int,
        tag: str = "Mới",
        builtin: bool = False,
    ) -> dict:
        clean = code.strip().upper()
        now = utc_now_iso()
        with self.db.lock:
            self.db.conn.execute(
                """
                INSERT INTO promos (
                    code, title, description, promo_type, value, max_discount_vnd, tag, builtin, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    promo_type = excluded.promo_type,
                    value = excluded.value,
                    max_discount_vnd = excluded.max_discount_vnd,
                    tag = excluded.tag,
                    created_at = excluded.created_at
                """,
                (clean, title, desc, promo_type, int(value), int(max_val), tag, 1 if builtin else 0, now),
            )
            return self.get_promo(clean)

    def delete_promo(self, code: str) -> bool:
        clean = (code or "").strip().upper()
        with self.db.lock:
            cur = self.db.conn.execute("DELETE FROM promos WHERE code = ?", (clean,))
            return cur.rowcount > 0

    # ---- user loyalty (điểm danh, điểm thưởng, voucher cá nhân đồng bộ theo user) ----
    @staticmethod
    def _default_loyalty() -> dict:
        return {
            "bonusPoints": 0,
            "spentPoints": 0,
            "checkinDates": [],
            "claimedVouchers": ["CHAOBAN"],
            "usedVouchers": [],
            "giftDate": "",
            "refUsed": False,
            "feedbackSent": False,
            "feedbackRewarded": False,
            "selectedVoucher": "",
        }

    def get_loyalty(self, user_id: int) -> dict:
        base = self._default_loyalty()
        with self.db.lock:
            r = self.db.conn.execute(
                "SELECT state_json FROM user_loyalty WHERE user_id = ?", (user_id,)
            ).fetchone()
            if r:
                try:
                    loaded = json.loads(r["state_json"])
                    if isinstance(loaded, dict):
                        base.update(loaded)
                except Exception:
                    pass
        return base

    def save_loyalty(self, user_id: int, data: dict) -> dict:
        clean = self._default_loyalty()
        if isinstance(data, dict):
            clean["bonusPoints"] = max(0, int(data.get("bonusPoints", 0) or 0))
            clean["spentPoints"] = max(0, int(data.get("spentPoints", 0) or 0))
            clean["checkinDates"] = [
                str(x)[:20] for x in (data.get("checkinDates") or [])[:366] if isinstance(x, str)
            ]
            clean["claimedVouchers"] = [
                str(x).strip().upper()[:24]
                for x in (data.get("claimedVouchers") or ["CHAOBAN"])[:60]
                if str(x).strip()
            ]
            clean["usedVouchers"] = [
                str(x).strip().upper()[:24]
                for x in (data.get("usedVouchers") or [])[:60]
                if str(x).strip()
            ]
            clean["giftDate"] = str(data.get("giftDate") or "")[:20]
            clean["refUsed"] = bool(data.get("refUsed", False))
            clean["feedbackSent"] = bool(data.get("feedbackSent", False))
            clean["feedbackRewarded"] = bool(data.get("feedbackRewarded", False))
            clean["selectedVoucher"] = str(data.get("selectedVoucher") or "").strip().upper()[:24]

        now = utc_now_iso()
        with self.db.lock:
            self.db.conn.execute(
                """
                INSERT INTO user_loyalty (user_id, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, json.dumps(clean, ensure_ascii=False), now),
            )
        return clean

    # ---- feedback (góp ý & đánh giá của người dùng thử) ----
    def get_user_feedback(self, user_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                "SELECT * FROM feedback WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def create_feedback(self, user_id: int, rating: int, category: str, comment: str) -> dict | None:
        now = utc_now_iso()
        with self.db.lock:
            existing = self.db.conn.execute(
                "SELECT id FROM feedback WHERE user_id = ? LIMIT 1",
                (user_id,),
            ).fetchone()
            if existing:
                return None
            cur = self.db.conn.execute(
                "INSERT INTO feedback (user_id, rating, category, comment, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, rating, category, comment, now),
            )
            return {"id": cur.lastrowid, "user_id": user_id, "rating": rating, "category": category, "comment": comment, "created_at": now}

    def list_feedback(self, limit: int = 200) -> list[dict]:
        with self.db.lock:
            rows = self.db.conn.execute(
                """
                SELECT f.*, u.full_name, u.username, u.phone, u.email
                FROM feedback f JOIN users u ON f.user_id = u.id
                ORDER BY f.id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---- settings ----
    def get_setting(self, key: str, default: str = "") -> str:
        with self.db.lock:
            r = self.db.conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
            return r["value"] if r else default

    def set_setting(self, key: str, value: str) -> None:
        with self.db.lock:
            self.db.conn.execute(
                "INSERT INTO app_settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
