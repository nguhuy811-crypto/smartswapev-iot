"""Domain constants, enums, and error types for SmartSwapEV IoT."""

from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    RIDER = "RIDER"


class StationStatus(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    EMERGENCY = "EMERGENCY"
    MAINTENANCE = "MAINTENANCE"


class SlotStatus(str, Enum):
    EMPTY = "EMPTY"
    CHARGING = "CHARGING"
    READY = "READY"
    RESERVED = "RESERVED"
    FAULT = "FAULT"
    QUARANTINE = "QUARANTINE"


class BMSStatus(str, Enum):
    OK = "OK"
    OVERTEMP = "OVERTEMP"
    CELL_IMBALANCE = "CELL_IMBALANCE"
    OVERCURRENT = "OVERCURRENT"
    DEGRADED = "DEGRADED"


class SwapState(str, Enum):
    INITIATED = "INITIATED"
    AWAITING_RETURN = "AWAITING_RETURN"
    BMS_CHECKING = "BMS_CHECKING"
    DISPENSING = "DISPENSING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class AlertSeverity(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertStatus(str, Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class CommandType(str, Enum):
    UNLOCK_SLOT = "UNLOCK_SLOT"
    LOCK_SLOT = "LOCK_SLOT"
    SET_CHARGER = "SET_CHARGER"
    SET_CHARGE_CURRENT = "SET_CHARGE_CURRENT"
    SET_FAN = "SET_FAN"
    SET_BUZZER = "SET_BUZZER"
    TRIGGER_FIRE_SUPPRESSION = "TRIGGER_FIRE_SUPPRESSION"
    QUARANTINE_SLOT = "QUARANTINE_SLOT"
    REPAIR_SLOT = "REPAIR_SLOT"
    SET_MAINTENANCE = "SET_MAINTENANCE"
    RESET_ALARM = "RESET_ALARM"


class AppError(Exception):
    """Domain/service exception mapped directly to an HTTP status code."""

    def __init__(self, message: str, status_code: int = 400, code: str = "BAD_REQUEST"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
