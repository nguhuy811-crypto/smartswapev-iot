using System.Globalization;
using System.Text.Json;

namespace SmartSwapEV.Core.Domain;

public sealed record ResolutionStepSpec(
    string Label,
    string Kind = "manual",
    string? Action = null,
    Dictionary<string, object?>? Extra = null,
    string? Cond = null);

public sealed record PlaybookSpec(
    string Id,
    string Title,
    string Severity,
    bool NotifyRiders,
    (string Level, string Title, string Message)? Notice,
    IReadOnlyList<(string Action, Dictionary<string, object?> Extra, string Label)> Steps,
    IReadOnlyList<string> Resolution);

/// <summary>
/// Helpers to safely read typed values from SQLite dictionary rows or parsed JSON bodies.
/// </summary>
public static class RowExtensions
{
    public static long AsLong(this IDictionary<string, object?> row, string key, long def = 0)
    {
        if (!row.TryGetValue(key, out var val) || val is null)
            return def;
        return val switch
        {
            long l => l,
            int i => i,
            double d => (long)d,
            decimal m => (long)m,
            bool b => b ? 1 : 0,
            JsonElement je => je.ValueKind switch
            {
                JsonValueKind.Number when je.TryGetInt64(out var jl) => jl,
                JsonValueKind.Number => (long)je.GetDouble(),
                JsonValueKind.String when long.TryParse(je.GetString(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var sl) => sl,
                JsonValueKind.True => 1,
                JsonValueKind.False => 0,
                _ => def,
            },
            string s when long.TryParse(s, NumberStyles.Integer, CultureInfo.InvariantCulture, out var parsed) => parsed,
            _ => def,
        };
    }

    public static long? AsNullableLong(this IDictionary<string, object?> row, string key)
    {
        if (!row.TryGetValue(key, out var val) || val is null)
            return null;
        if (val is JsonElement je && je.ValueKind == JsonValueKind.Null)
            return null;
        return row.AsLong(key);
    }

    public static double AsDouble(this IDictionary<string, object?> row, string key, double def = 0.0)
    {
        if (!row.TryGetValue(key, out var val) || val is null)
            return def;
        return val switch
        {
            double d => d,
            float f => f,
            long l => l,
            int i => i,
            decimal m => (double)m,
            JsonElement je => je.ValueKind switch
            {
                JsonValueKind.Number => je.GetDouble(),
                JsonValueKind.String when double.TryParse(je.GetString(), NumberStyles.Float, CultureInfo.InvariantCulture, out var sd) => sd,
                _ => def,
            },
            string s when double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out var parsed) => parsed,
            _ => def,
        };
    }

    public static string AsString(this IDictionary<string, object?> row, string key, string def = "")
    {
        if (!row.TryGetValue(key, out var val) || val is null)
            return def;
        return val switch
        {
            string s => s,
            JsonElement je => je.ValueKind switch
            {
                JsonValueKind.Null or JsonValueKind.Undefined => def,
                JsonValueKind.String => je.GetString() ?? def,
                _ => je.ToString(),
            },
            _ => Convert.ToString(val, CultureInfo.InvariantCulture) ?? def,
        };
    }

    public static bool AsBool(this IDictionary<string, object?> row, string key, bool def = false)
    {
        if (!row.TryGetValue(key, out var val) || val is null)
            return def;
        return val switch
        {
            bool b => b,
            long l => l != 0,
            int i => i != 0,
            double d => Math.Abs(d) > double.Epsilon,
            JsonElement je => je.ValueKind switch
            {
                JsonValueKind.True => true,
                JsonValueKind.False => false,
                JsonValueKind.Number => je.GetDouble() != 0,
                JsonValueKind.String => bool.TryParse(je.GetString(), out var sb) ? sb : je.GetString() == "1",
                _ => def,
            },
            string s => s == "1" || s.Equals("true", StringComparison.OrdinalIgnoreCase),
            _ => def,
        };
    }
}
