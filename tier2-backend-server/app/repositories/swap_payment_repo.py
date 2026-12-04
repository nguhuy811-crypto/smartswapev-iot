"""Swap session and wallet transaction data access repository."""

from __future__ import annotations

from app.database.db import Database, utc_now_iso


class SwapPaymentRepository:
    """Repository for battery swap sessions and payment transactions."""

    def __init__(self, db: Database):
        self.db = db

    def create_swap_session(
        self,
        session_code: str,
        user_id: int,
        station_id: int,
        auth_method: str,
        qr_token: str | None,
        state: str,
        return_slot_id: int,
        dispense_slot_id: int,
        returned_battery_id: int,
        dispensed_battery_id: int,
        return_soc: float,
        dispense_soc: float,
    ) -> dict:
        now = utc_now_iso()
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO swap_sessions (
                    session_code, user_id, station_id, auth_method, qr_token, state,
                    return_slot_id, dispense_slot_id, returned_battery_id, dispensed_battery_id,
                    return_soc, dispense_soc, energy_delta_wh, fee_vnd, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, 0, ?, ?)
                """,
                (
                    session_code,
                    user_id,
                    station_id,
                    auth_method,
                    qr_token,
                    state,
                    return_slot_id,
                    dispense_slot_id,
                    returned_battery_id,
                    dispensed_battery_id,
                    return_soc,
                    dispense_soc,
                    now,
                    now,
                ),
            )
            return self.get_swap_by_id(cur.lastrowid)

    def get_swap_by_id(self, swap_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                self._base_swap_select() + " WHERE sw.id = ?",
                (swap_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_swap_by_code_or_id(self, identifier: str) -> dict | None:
        with self.db.lock:
            if identifier.isdigit():
                row = self.db.conn.execute(
                    self._base_swap_select() + " WHERE sw.id = ?",
                    (int(identifier),),
                ).fetchone()
            else:
                row = self.db.conn.execute(
                    self._base_swap_select() + " WHERE sw.session_code = ?",
                    (identifier,),
                ).fetchone()
            return dict(row) if row else None

    def get_active_swap_for_user(self, user_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                self._base_swap_select()
                + " WHERE sw.user_id = ? AND sw.state IN ('INITIATED','AWAITING_RETURN','BMS_CHECKING','DISPENSING') ORDER BY sw.id DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_active_swap_for_station(self, station_id: int) -> dict | None:
        with self.db.lock:
            row = self.db.conn.execute(
                self._base_swap_select()
                + " WHERE sw.station_id = ? AND sw.state IN ('INITIATED','AWAITING_RETURN','BMS_CHECKING','DISPENSING') ORDER BY sw.id DESC LIMIT 1",
                (station_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_swaps(self, user_id: int | None = None, limit: int = 50) -> list[dict]:
        with self.db.lock:
            if user_id is not None:
                rows = self.db.conn.execute(
                    self._base_swap_select() + " WHERE sw.user_id = ? ORDER BY sw.id DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    self._base_swap_select() + " ORDER BY sw.id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def update_swap(self, swap_id: int, **kwargs) -> dict | None:
        with self.db.lock:
            fields: list[str] = []
            params: list[object] = []
            for key, value in kwargs.items():
                fields.append(f"{key} = ?")
                params.append(value)
            fields.append("updated_at = ?")
            params.append(utc_now_iso())
            params.append(swap_id)
            self.db.conn.execute(
                f"UPDATE swap_sessions SET {', '.join(fields)} WHERE id = ?",
                params,
            )
            return self.get_swap_by_id(swap_id)

    def create_transaction(
        self,
        tx_code: str,
        user_id: int,
        swap_session_id: int | None,
        tx_type: str,
        amount_vnd: int,
        balance_after_vnd: int,
        payment_method: str,
        description: str,
    ) -> dict:
        now = utc_now_iso()
        with self.db.lock:
            cur = self.db.conn.execute(
                """
                INSERT INTO transactions (
                    tx_code, user_id, swap_session_id, tx_type, amount_vnd,
                    balance_after_vnd, payment_method, description, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tx_code,
                    user_id,
                    swap_session_id,
                    tx_type,
                    amount_vnd,
                    balance_after_vnd,
                    payment_method,
                    description,
                    now,
                ),
            )
            row = self.db.conn.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def list_transactions(self, user_id: int | None = None, limit: int = 50) -> list[dict]:
        with self.db.lock:
            if user_id is not None:
                rows = self.db.conn.execute(
                    """
                    SELECT t.*, u.username, sw.session_code
                    FROM transactions t
                    JOIN users u ON t.user_id = u.id
                    LEFT JOIN swap_sessions sw ON t.swap_session_id = sw.id
                    WHERE t.user_id = ?
                    ORDER BY t.id DESC
                    LIMIT ?
                    """,
                    (user_id, limit),
                ).fetchall()
            else:
                rows = self.db.conn.execute(
                    """
                    SELECT t.*, u.username, sw.session_code
                    FROM transactions t
                    JOIN users u ON t.user_id = u.id
                    LEFT JOIN swap_sessions sw ON t.swap_session_id = sw.id
                    ORDER BY t.id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def user_stats(self, user_id: int, since_date: str) -> dict:
        """Tổng hợp lượt đổi, năng lượng, chi tiêu và chi tiêu theo ngày kể từ since_date (YYYY-MM-DD)."""
        with self.db.lock:
            row = self.db.conn.execute(
                """
                SELECT COUNT(*) AS swaps,
                       COALESCE(SUM(energy_delta_wh), 0) AS energy_wh,
                       COALESCE(SUM(fee_vnd), 0) AS spent_vnd
                FROM swap_sessions WHERE user_id = ? AND state = 'COMPLETED'
                """,
                (user_id,),
            ).fetchone()
            daily_rows = self.db.conn.execute(
                """
                SELECT substr(created_at, 1, 10) AS day, SUM(-amount_vnd) AS spent
                FROM transactions
                WHERE user_id = ? AND tx_type = 'SWAP_PAYMENT' AND substr(created_at, 1, 10) >= ?
                GROUP BY day
                """,
                (user_id, since_date),
            ).fetchall()
            return {
                "swaps": int(row["swaps"]),
                "energy_wh": float(row["energy_wh"]),
                "spent_vnd": int(row["spent_vnd"]),
                "daily": {r["day"]: int(r["spent"] or 0) for r in daily_rows},
            }

    @staticmethod
    def _base_swap_select() -> str:
        return """
            SELECT sw.*,
                   u.username, u.full_name, u.vehicle_plate,
                   st.station_code, st.name AS station_name,
                   rs.slot_number AS return_slot_number,
                   ds.slot_number AS dispense_slot_number,
                   rb.battery_uid AS returned_battery_uid,
                   dbat.battery_uid AS dispensed_battery_uid
            FROM swap_sessions sw
            JOIN users u ON sw.user_id = u.id
            JOIN stations st ON sw.station_id = st.id
            LEFT JOIN slots rs ON sw.return_slot_id = rs.id
            LEFT JOIN slots ds ON sw.dispense_slot_id = ds.id
            LEFT JOIN batteries rb ON sw.returned_battery_id = rb.id
            LEFT JOIN batteries dbat ON sw.dispensed_battery_id = dbat.id
        """
