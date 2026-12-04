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

    # ---- feedback (góp ý & đánh giá của người dùng thử) ----
    def create_feedback(self, user_id: int, rating: int, category: str, comment: str) -> dict:
        with self.db.lock:
            cur = self.db.conn.execute(
                "INSERT INTO feedback (user_id, rating, category, comment, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, rating, category, comment, utc_now_iso()),
            )
            return {"id": cur.lastrowid, "rating": rating, "category": category, "comment": comment}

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
