using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.RegularExpressions;
using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.Core.Security;

/// <summary>
/// Cryptography, phone normalization, UTC timestamps, and JSON serialization helpers.
/// Binary formats (PBKDF2-SHA256 hashes &amp; Base64Url HMAC-SHA256 tokens) are 100% compatible with the Python service.
/// </summary>
public static partial class CryptoHelper
{
    public static readonly JsonSerializerOptions JsonOptions = new()
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        WriteIndented = false,
    };

    [GeneratedRegex(@"[\s.\-()]")]
    private static partial Regex PhoneStripRegex();

    public static string UtcNowIso() => DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture);

    public static DateTime ParseUtcIso(string? iso)
    {
        if (string.IsNullOrWhiteSpace(iso))
            return DateTime.MinValue;
        if (DateTime.TryParseExact(
            iso.Trim(),
            "yyyy-MM-dd'T'HH:mm:ss'Z'",
            CultureInfo.InvariantCulture,
            DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
            out var dt))
        {
            return dt;
        }
        return DateTime.TryParse(iso, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal, out dt)
            ? dt
            : DateTime.MinValue;
    }

    public static string NormalizePhone(string? raw)
    {
        var s = PhoneStripRegex().Replace(raw ?? "", "");
        if (s.StartsWith("+84", StringComparison.Ordinal))
            s = "0" + s[3..];
        else if (s.StartsWith("84", StringComparison.Ordinal) && s.Length == 11)
            s = "0" + s[2..];
        return s;
    }

    public static string RandomHex(int numBytes) =>
        Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(numBytes));

    public static string RandomUrlSafe(int numBytes) =>
        Base64UrlEncode(RandomNumberGenerator.GetBytes(numBytes));

    public static string Sha256Hex(string input)
    {
        var hash = SHA256.HashData(Encoding.UTF8.GetBytes(input));
        return Convert.ToHexStringLower(hash);
    }

    public static string HashPassword(string password, string? salt = null, int iterations = 120000)
    {
        var actualSalt = string.IsNullOrEmpty(salt) ? RandomHex(16) : salt;
        var derived = Rfc2898DeriveBytes.Pbkdf2(
            Encoding.UTF8.GetBytes(password),
            Encoding.UTF8.GetBytes(actualSalt),
            iterations,
            HashAlgorithmName.SHA256,
            32);
        return $"pbkdf2_sha256${actualSalt}${Convert.ToHexStringLower(derived)}";
    }

    public static bool VerifyPassword(string password, string? storedHash, int iterations = 120000)
    {
        if (string.IsNullOrEmpty(storedHash))
            return false;
        var parts = storedHash.Split('$', 3);
        if (parts.Length != 3 || parts[0] != "pbkdf2_sha256")
            return false;
        var actual = HashPassword(password, parts[1], iterations);
        return CryptographicOperations.FixedTimeEquals(
            Encoding.UTF8.GetBytes(actual),
            Encoding.UTF8.GetBytes(storedHash));
    }

    public static string SignPayload(IDictionary<string, object?> payload, byte[] secret)
    {
        var sorted = new SortedDictionary<string, object?>(payload, StringComparer.Ordinal);
        var raw = JsonSerializer.SerializeToUtf8Bytes(sorted, JsonOptions);
        var b64 = Base64UrlEncode(raw);
        var sigBytes = HMACSHA256.HashData(secret, Encoding.ASCII.GetBytes(b64));
        var sig = Convert.ToHexStringLower(sigBytes);
        return $"{b64}.{sig}";
    }

    public static Dictionary<string, JsonElement> VerifySignedPayload(string token, byte[] secret)
    {
        var dotIdx = token.IndexOf('.');
        if (dotIdx <= 0 || dotIdx == token.Length - 1)
            throw new AppException("Token không đúng định dạng", 401, "INVALID_TOKEN");

        var b64 = token[..dotIdx];
        var sig = token[(dotIdx + 1)..];
        var expectedSig = Convert.ToHexStringLower(HMACSHA256.HashData(secret, Encoding.ASCII.GetBytes(b64)));

        var sigBytes = Encoding.ASCII.GetBytes(sig);
        var expBytes = Encoding.ASCII.GetBytes(expectedSig);
        if (sigBytes.Length != expBytes.Length || !CryptographicOperations.FixedTimeEquals(sigBytes, expBytes))
            throw new AppException("Chữ ký token không hợp lệ", 401, "INVALID_TOKEN");

        Dictionary<string, JsonElement>? payload;
        try
        {
            var raw = Base64UrlDecode(b64);
            payload = JsonSerializer.Deserialize<Dictionary<string, JsonElement>>(raw);
            if (payload is null)
                throw new InvalidOperationException("Null token payload");
        }
        catch
        {
            throw new AppException("Không giải mã được token", 401, "INVALID_TOKEN");
        }

        var exp = payload.TryGetValue("exp", out var expEl) && expEl.TryGetInt64(out var expVal) ? expVal : 0;
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        if (exp < now)
            throw new AppException("Token đã hết hạn", 401, "TOKEN_EXPIRED");

        return payload;
    }

    public static string Base64UrlEncode(byte[] bytes) =>
        Convert.ToBase64String(bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_');

    public static byte[] Base64UrlDecode(string b64Url)
    {
        var s = b64Url.Replace('-', '+').Replace('_', '/');
        var mod = s.Length % 4;
        if (mod > 0)
            s += new string('=', 4 - mod);
        return Convert.FromBase64String(s);
    }

    public static string FormatVnd(long val) =>
        val.ToString("N0", CultureInfo.InvariantCulture).Replace(",", ".");

    public static string JsonSerialize(object? obj) => JsonSerializer.Serialize(obj, JsonOptions);
}
