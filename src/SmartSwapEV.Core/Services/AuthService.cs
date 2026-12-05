using System.Collections.Concurrent;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// Authentication: password (username/phone/Gmail), SMS OTP, registration,
/// biometric device login, HMAC tokens, RFID, and dynamic QR.
/// </summary>
public sealed partial class AuthService
{
    private sealed class OtpEntry
    {
        public required string Code { get; init; }
        public required double Exp { get; init; }
        public int Attempts { get; set; }
        public required double SentAt { get; init; }
    }

    [GeneratedRegex(@"^0\d{9}$")]
    private static partial Regex PhoneRegex();

    [GeneratedRegex(@"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")]
    private static partial Regex EmailRegex();

    [GeneratedRegex(@"^[A-Z0-9][A-Z0-9_-]{3,31}$")]
    private static partial Regex BatteryUidRegex();

    private readonly UserRepository _userRepo;
    private readonly BatteryTelemetryRepository _batteryRepo;
    private readonly AppSettings _settings;
    private readonly byte[] _secret;
    private readonly object _otpLock = new();
    private readonly Dictionary<string, OtpEntry> _otpStore = new(StringComparer.Ordinal);

    public AuthService(UserRepository userRepo, BatteryTelemetryRepository batteryRepo, AppSettings settings)
    {
        _userRepo = userRepo;
        _batteryRepo = batteryRepo;
        _settings = settings;
        _secret = Encoding.UTF8.GetBytes(settings.HmacSecret);
    }

    private string SignPayload(IDictionary<string, object?> payload) =>
        CryptoHelper.SignPayload(payload, _secret);

    private Dictionary<string, JsonElement> VerifySignedPayload(string token) =>
        CryptoHelper.VerifySignedPayload(token, _secret);

    private Dictionary<string, object?> CreateSession(Dictionary<string, object?> user, string channel)
    {
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var token = SignPayload(new Dictionary<string, object?>
        {
            ["typ"] = "ACCESS",
            ["sub"] = user.AsLong("id"),
            ["username"] = user.AsString("username"),
            ["role"] = user.AsString("role"),
            ["amr"] = channel,
            ["iat"] = now,
            ["exp"] = now + AppSettings.TokenTtlSeconds,
        });
        var publicUser = new Dictionary<string, object?>(user, StringComparer.Ordinal);
        publicUser.Remove("password_hash");
        return new Dictionary<string, object?>
        {
            ["token"] = token,
            ["user"] = publicUser,
            ["login_method"] = channel,
        };
    }

    public Dictionary<string, object?> AuthenticateBearer(string? authHeader)
    {
        if (string.IsNullOrEmpty(authHeader) || !authHeader.StartsWith("Bearer ", StringComparison.Ordinal))
            throw new AppException("Thiếu header Authorization Bearer", 401, "UNAUTHORIZED");
        var payload = VerifySignedPayload(authHeader[7..].Trim());
        var typ = payload.TryGetValue("typ", out var typEl) ? typEl.GetString() : null;
        if (typ != "ACCESS")
            throw new AppException("Loại token không hợp lệ", 401, "INVALID_TOKEN");
        if (!payload.TryGetValue("sub", out var subEl) || !subEl.TryGetInt64(out var userId))
            throw new AppException("Token không hợp lệ", 401, "INVALID_TOKEN");
        var user = _userRepo.GetById(userId);
        if (user is null)
            throw new AppException("Tài khoản không tồn tại", 401, "UNAUTHORIZED");
        return user;
    }

    public Dictionary<string, object?> Login(string identifier, string password)
    {
        var user = _userRepo.GetByIdentifier(identifier);
        if (user is null || !CryptoHelper.VerifyPassword(password, user.AsString("password_hash"), _settings.Pbkdf2Iterations))
            throw new AppException("Sai số điện thoại/Gmail hoặc mật khẩu", 401, "INVALID_CREDENTIALS");
        return CreateSession(user, "PASSWORD");
    }

    public Dictionary<string, object?> Register(
        string fullName, string phone, string email, string password, string vehiclePlate = "", string batteryUid = "")
    {
        var cleanName = (fullName ?? "").Trim();
        var cleanPhone = CryptoHelper.NormalizePhone(phone);
        var cleanEmail = (email ?? "").Trim().ToLowerInvariant();
        var cleanPlate = (vehiclePlate ?? "").Trim().ToUpperInvariant();
        var cleanBat = (batteryUid ?? "").Trim().ToUpperInvariant();

        if (cleanName.Length < 2)
            throw new AppException("Vui lòng nhập họ tên", 400, "INVALID_NAME");
        if (!PhoneRegex().IsMatch(cleanPhone))
            throw new AppException("Số điện thoại không hợp lệ (10 số, bắt đầu bằng 0)", 400, "INVALID_PHONE");
        if (!EmailRegex().IsMatch(cleanEmail))
            throw new AppException("Địa chỉ Gmail/email không hợp lệ", 400, "INVALID_EMAIL");
        if ((password ?? "").Length < 6)
            throw new AppException("Mật khẩu phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD");
        if (!BatteryUidRegex().IsMatch(cleanBat))
            throw new AppException("Vui lòng nhập mã số pin trên xe hợp lệ (4–32 ký tự, VD: BAT-LFP-101)", 400, "INVALID_BATTERY_UID");
        if (_userRepo.PhoneTaken(cleanPhone))
            throw new AppException("Số điện thoại đã được đăng ký", 409, "PHONE_TAKEN");
        if (_userRepo.EmailTaken(cleanEmail))
            throw new AppException("Gmail/email đã được đăng ký", 409, "EMAIL_TAKEN");
        if (_batteryRepo.GetByUid(cleanBat) is not null)
            throw new AppException("Mã số pin này đã tồn tại trong hệ thống", 409, "BATTERY_UID_EXISTS");

        _userRepo.CreateRider(
            cleanName,
            cleanPhone,
            cleanEmail,
            CryptoHelper.HashPassword(password!, iterations: _settings.Pbkdf2Iterations),
            cleanPlate,
            cleanBat);

        var user = _userRepo.GetByIdentifier(cleanPhone)!;
        var session = CreateSession(user, "PASSWORD");
        session["battery_uid"] = cleanBat;
        return session;
    }

    public Dictionary<string, object?> RegisterBatteryOnce(IDictionary<string, object?> user, string batteryUid)
    {
        if (user.AsBool("battery_registered_once"))
            throw new AppException("Tài khoản đã thực hiện đăng ký mã pin ban đầu (chỉ được nhập 1 lần)", 409, "BATTERY_ALREADY_REGISTERED");
        var cleanBat = (batteryUid ?? "").Trim().ToUpperInvariant();
        if (!BatteryUidRegex().IsMatch(cleanBat))
            throw new AppException("Mã số pin không hợp lệ (4–32 ký tự chữ/số/gạch ngang, VD: BAT-LFP-101)", 400, "INVALID_BATTERY_UID");
        return _userRepo.RegisterBatteryOnce(user.AsLong("id"), cleanBat);
    }

    public void ChangePassword(IDictionary<string, object?> user, string oldPassword, string newPassword)
    {
        var full = _userRepo.GetByUsername(user.AsString("username"));
        if (full is null || !CryptoHelper.VerifyPassword(oldPassword ?? "", full.AsString("password_hash"), _settings.Pbkdf2Iterations))
            throw new AppException("Mật khẩu hiện tại không đúng", 400, "INVALID_PASSWORD");
        if ((newPassword ?? "").Length < 6)
            throw new AppException("Mật khẩu mới phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD");
        _userRepo.UpdatePasswordHash(user.AsLong("id"), CryptoHelper.HashPassword(newPassword!, iterations: _settings.Pbkdf2Iterations));
    }

    public Dictionary<string, object?> UpdateProfile(IDictionary<string, object?> user, IDictionary<string, object?> payload)
    {
        var userId = user.AsLong("id");
        var fullName = (payload.ContainsKey("full_name") ? payload.AsString("full_name") : user.AsString("full_name")).Trim();
        var rawPhone = payload.ContainsKey("phone") ? payload.AsString("phone") : user.AsString("phone");
        var phone = CryptoHelper.NormalizePhone(rawPhone);
        var email = (payload.ContainsKey("email") ? payload.AsString("email") : user.AsString("email")).Trim().ToLowerInvariant();
        var plate = (payload.ContainsKey("vehicle_plate") ? payload.AsString("vehicle_plate") : user.AsString("vehicle_plate")).Trim().ToUpperInvariant();

        if (fullName.Length < 2)
            throw new AppException("Vui lòng nhập họ tên", 400, "INVALID_NAME");
        if (!string.IsNullOrEmpty(phone) && !PhoneRegex().IsMatch(phone))
            throw new AppException("Số điện thoại không hợp lệ", 400, "INVALID_PHONE");
        if (!string.IsNullOrEmpty(email) && !EmailRegex().IsMatch(email))
            throw new AppException("Gmail/email không hợp lệ", 400, "INVALID_EMAIL");
        if (!string.IsNullOrEmpty(phone) && _userRepo.PhoneTaken(phone, excludeUserId: userId))
            throw new AppException("Số điện thoại đã thuộc về tài khoản khác", 409, "PHONE_TAKEN");
        if (!string.IsNullOrEmpty(email) && _userRepo.EmailTaken(email, excludeUserId: userId))
            throw new AppException("Gmail/email đã thuộc về tài khoản khác", 409, "EMAIL_TAKEN");

        return _userRepo.UpdateProfile(userId, fullName, phone, email, plate)!;
    }

    public Dictionary<string, object?> RequestOtp(string phone)
    {
        var p = CryptoHelper.NormalizePhone(phone);
        if (!PhoneRegex().IsMatch(p))
            throw new AppException("Số điện thoại không hợp lệ", 400, "INVALID_PHONE");
        var user = _userRepo.GetByIdentifier(p);
        if (user is null || user.AsString("phone") != p)
            throw new AppException("Số điện thoại chưa đăng ký tài khoản", 404, "PHONE_NOT_FOUND");

        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() / 1000.0;
        string code;
        lock (_otpLock)
        {
            if (_otpStore.TryGetValue(p, out var prev) && now - prev.SentAt < AppSettings.OtpResendCooldownSeconds)
            {
                var wait = (int)(AppSettings.OtpResendCooldownSeconds - (now - prev.SentAt)) + 1;
                throw new AppException($"Vui lòng đợi {wait} giây để gửi lại mã", 429, "OTP_COOLDOWN");
            }
            code = RandomNumberGenerator.GetInt32(0, 1_000_000).ToString("D6");
            _otpStore[p] = new OtpEntry
            {
                Code = code,
                Exp = now + AppSettings.OtpTtlSeconds,
                SentAt = now,
            };
        }

        return new Dictionary<string, object?>
        {
            ["sent"] = true,
            ["masked_phone"] = p[..3] + "****" + p[^3..],
            ["expires_in_seconds"] = AppSettings.OtpTtlSeconds,
            ["resend_after_seconds"] = AppSettings.OtpResendCooldownSeconds,
            ["demo_otp"] = code,
        };
    }

    public Dictionary<string, object?> VerifyOtp(string phone, string otp)
    {
        var p = CryptoHelper.NormalizePhone(phone);
        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() / 1000.0;
        lock (_otpLock)
        {
            if (!_otpStore.TryGetValue(p, out var entry) || entry.Exp < now)
            {
                _otpStore.Remove(p);
                throw new AppException("Mã OTP đã hết hạn, vui lòng gửi lại", 400, "OTP_EXPIRED");
            }
            entry.Attempts++;
            if (entry.Attempts > AppSettings.OtpMaxAttempts)
            {
                _otpStore.Remove(p);
                throw new AppException("Nhập sai quá nhiều lần, vui lòng gửi lại mã", 429, "OTP_LOCKED");
            }
            var expectedBytes = Encoding.UTF8.GetBytes(entry.Code);
            var actualBytes = Encoding.UTF8.GetBytes((otp ?? "").Trim());
            if (expectedBytes.Length != actualBytes.Length || !CryptographicOperations.FixedTimeEquals(expectedBytes, actualBytes))
                throw new AppException("Mã OTP không đúng", 400, "OTP_INVALID");
            _otpStore.Remove(p);
        }
        var user = _userRepo.GetByIdentifier(p)!;
        return CreateSession(user, "SMS_OTP");
    }

    public Dictionary<string, object?> EnrollBiometric(IDictionary<string, object?> user, string credentialId, string deviceName, string method)
    {
        var cid = (credentialId ?? "").Trim();
        var m = string.IsNullOrWhiteSpace(method) ? "WEBAUTHN" : method.Trim().ToUpperInvariant();
        if (cid.Length < 8)
            throw new AppException("Mã thiết bị sinh trắc học không hợp lệ", 400, "INVALID_CREDENTIAL");
        if (m is not ("WEBAUTHN" or "SIMULATED"))
            throw new AppException("Phương thức sinh trắc học không hợp lệ", 400, "INVALID_METHOD");
        var secret = CryptoHelper.RandomUrlSafe(32);
        var name = string.IsNullOrWhiteSpace(deviceName) ? "Thiết bị không tên" : deviceName.Trim();
        if (name.Length > 80) name = name[..80];

        var rec = _userRepo.AddBiometric(user.AsLong("id"), cid, name, m, CryptoHelper.Sha256Hex(secret));
        rec.Remove("secret_hash");
        return new Dictionary<string, object?>
        {
            ["device_secret"] = secret,
            ["credential"] = rec,
        };
    }

    public Dictionary<string, object?> BiometricLogin(string credentialId, string deviceSecret)
    {
        var rec = _userRepo.GetBiometric((credentialId ?? "").Trim());
        var actualHash = CryptoHelper.Sha256Hex(deviceSecret ?? "");
        if (rec is null)
            throw new AppException("Thiết bị chưa được bật đăng nhập vân tay hoặc đã bị thu hồi. Vui lòng đăng nhập bằng mật khẩu.", 401, "BIOMETRIC_REVOKED");

        var storedBytes = Encoding.ASCII.GetBytes(rec.AsString("secret_hash"));
        var actualBytes = Encoding.ASCII.GetBytes(actualHash);
        if (storedBytes.Length != actualBytes.Length || !CryptographicOperations.FixedTimeEquals(storedBytes, actualBytes))
            throw new AppException("Thiết bị chưa được bật đăng nhập vân tay hoặc đã bị thu hồi. Vui lòng đăng nhập bằng mật khẩu.", 401, "BIOMETRIC_REVOKED");

        var user = _userRepo.GetById(rec.AsLong("user_id"));
        if (user is null)
            throw new AppException("Tài khoản không tồn tại", 401, "UNAUTHORIZED");
        _userRepo.TouchBiometric(rec.AsString("credential_id"));
        return CreateSession(user, "BIOMETRIC");
    }

    public List<Dictionary<string, object?>> ListBiometric(IDictionary<string, object?> user) =>
        _userRepo.ListBiometric(user.AsLong("id"));

    public int DisableBiometric(IDictionary<string, object?> user, string? credentialId = null) =>
        _userRepo.DeleteBiometric(user.AsLong("id"), string.IsNullOrWhiteSpace(credentialId) ? null : credentialId);

    public Dictionary<string, object?> IssueQrToken(long userId, string stationCode)
    {
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var exp = now + AppSettings.QrTokenTtlSeconds;
        var signed = SignPayload(new Dictionary<string, object?>
        {
            ["typ"] = "SWAP_QR",
            ["sub"] = userId,
            ["stn"] = stationCode,
            ["nonce"] = CryptoHelper.RandomHex(4),
            ["iat"] = now,
            ["exp"] = exp,
        });
        return new Dictionary<string, object?>
        {
            ["qr_token"] = $"SWAPQR-{signed}",
            ["station_code"] = stationCode,
            ["expires_in_seconds"] = AppSettings.QrTokenTtlSeconds,
            ["expires_at_epoch"] = exp,
        };
    }

    public Dictionary<string, JsonElement> VerifyQrToken(string? qrToken, long expectedUserId, string expectedStationCode)
    {
        if (string.IsNullOrEmpty(qrToken) || !qrToken.StartsWith("SWAPQR-", StringComparison.Ordinal))
            throw new AppException("Mã QR không đúng định dạng SWAPQR", 400, "INVALID_QR_TOKEN");
        Dictionary<string, JsonElement> payload;
        try
        {
            payload = VerifySignedPayload(qrToken["SWAPQR-".Length..]);
        }
        catch (AppException ex)
        {
            throw new AppException($"Mã QR không hợp lệ hoặc đã hết hạn: {ex.Message}", 400, "INVALID_QR_TOKEN");
        }
        var typ = payload.TryGetValue("typ", out var typEl) ? typEl.GetString() : null;
        if (typ != "SWAP_QR")
            throw new AppException("Mã QR không phải loại dùng để đổi pin", 400, "INVALID_QR_TOKEN");
        var sub = payload.TryGetValue("sub", out var subEl) && subEl.TryGetInt64(out var sVal) ? sVal : -1;
        if (sub != expectedUserId)
            throw new AppException("Mã QR không thuộc về tài khoản hiện tại", 403, "QR_USER_MISMATCH");
        var stn = payload.TryGetValue("stn", out var stnEl) ? stnEl.GetString() : null;
        if (stn != expectedStationCode)
            throw new AppException($"Mã QR cấp cho trạm {stn}, không khớp trạm {expectedStationCode}", 400, "QR_STATION_MISMATCH");
        return payload;
    }

    public Dictionary<string, object?> LookupRfid(string rfidUid)
    {
        var user = _userRepo.GetByRfid(rfidUid);
        if (user is null)
            throw new AppException($"Thẻ RFID '{rfidUid}' chưa được đăng ký", 404, "RFID_NOT_FOUND");
        return user;
    }
}
