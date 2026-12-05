namespace SmartSwapEV.Core.Domain;

public static class UserRoles
{
    public const string Admin = "ADMIN";
    public const string Rider = "RIDER";
}

public static class StationStatuses
{
    public const string Online = "ONLINE";
    public const string Offline = "OFFLINE";
    public const string Emergency = "EMERGENCY";
    public const string Maintenance = "MAINTENANCE";
}

public static class SlotStatuses
{
    public const string Empty = "EMPTY";
    public const string Charging = "CHARGING";
    public const string Ready = "READY";
    public const string Reserved = "RESERVED";
    public const string Fault = "FAULT";
    public const string Quarantine = "QUARANTINE";
}

public static class BmsStatuses
{
    public const string Ok = "OK";
    public const string Overtemp = "OVERTEMP";
    public const string CellImbalance = "CELL_IMBALANCE";
    public const string Overcurrent = "OVERCURRENT";
    public const string Degraded = "DEGRADED";
}

public static class SwapStates
{
    public const string Initiated = "INITIATED";
    public const string AwaitingReturn = "AWAITING_RETURN";
    public const string BmsChecking = "BMS_CHECKING";
    public const string Dispensing = "DISPENSING";
    public const string Completed = "COMPLETED";
    public const string Cancelled = "CANCELLED";
    public const string Failed = "FAILED";
    public const string Rejected = "REJECTED";
}

public static class AlertSeverities
{
    public const string Warning = "WARNING";
    public const string Critical = "CRITICAL";
}

public static class AlertStatuses
{
    public const string Open = "OPEN";
    public const string Acknowledged = "ACKNOWLEDGED";
    public const string Resolved = "RESOLVED";
}

public static class CommandTypes
{
    public const string UnlockSlot = "UNLOCK_SLOT";
    public const string LockSlot = "LOCK_SLOT";
    public const string SetCharger = "SET_CHARGER";
    public const string SetChargeCurrent = "SET_CHARGE_CURRENT";
    public const string SetFan = "SET_FAN";
    public const string SetBuzzer = "SET_BUZZER";
    public const string TriggerFireSuppression = "TRIGGER_FIRE_SUPPRESSION";
    public const string QuarantineSlot = "QUARANTINE_SLOT";
    public const string RepairSlot = "REPAIR_SLOT";
    public const string SetMaintenance = "SET_MAINTENANCE";
    public const string ResetAlarm = "RESET_ALARM";
}
