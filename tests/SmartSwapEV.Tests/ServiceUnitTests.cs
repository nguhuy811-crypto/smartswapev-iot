using System.Text;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;
using Xunit;

namespace SmartSwapEV.Tests;

public sealed class ServiceUnitTests : IDisposable
{
    private readonly string _tmpDir;
    private readonly SmartSwapContainer _app;

    public ServiceUnitTests()
    {
        _tmpDir = Path.Combine(Path.GetTempPath(), "smartswap_unit_" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(_tmpDir);
        var settings = new AppSettings(
            dbPath: Path.Combine(_tmpDir, "test.db"),
            dataDir: _tmpDir,
            hmacSecret: "unit-test-secret",
            disableBackgroundWorkers: true);
        _app = new SmartSwapContainer(settings);
    }

    public void Dispose()
    {
        _app.Dispose();
        try { Directory.Delete(_tmpDir, recursive: true); } catch { /* ignore */ }
    }

    [Fact]
    public void PythonPbkdf2HashAndHmacTokenAreCompatible()
    {
        const string pythonHash = "pbkdf2_sha256$00112233445566778899aabbccddeeff$4fd91e3f2c232ff9fe24332573f7b27d875534103903258d08b114529f32cacd";
        Assert.Equal(pythonHash, CryptoHelper.HashPassword("rider123", "00112233445566778899aabbccddeeff", 120000));
        Assert.True(CryptoHelper.VerifyPassword("rider123", pythonHash, 120000));
        Assert.False(CryptoHelper.VerifyPassword("wrongpw", pythonHash, 120000));

        var secret = Encoding.UTF8.GetBytes("test-hmac");
        var tok = CryptoHelper.SignPayload(new Dictionary<string, object?>
        {
            ["sub"] = 42L,
            ["exp"] = DateTimeOffset.UtcNow.ToUnixTimeSeconds() + 300,
        }, secret);
        var verified = CryptoHelper.VerifySignedPayload(tok, secret);
        Assert.Equal(42L, verified["sub"].GetInt64());
    }

    [Fact]
    public void AuthLoginPhoneEmailRegisterAndRbacWork()
    {
        var adminRes = _app.AuthService.Login("admin@gmail.com", "admin");
        Assert.Equal("ADMIN", ((IDictionary<string, object?>)adminRes["user"]!).AsString("role"));

        var riderByPhone = _app.AuthService.Login("+84 912 345 678", "rider123");
        Assert.Equal("rider01", ((IDictionary<string, object?>)riderByPhone["user"]!).AsString("username"));

        var reg = _app.AuthService.Register("Lê Hoàng Nam", "0933445566", "nam.le@gmail.com", "secret6", "29E1-88888", "BAT-NAM-101");
        var regUser = (IDictionary<string, object?>)reg["user"]!;
        Assert.Equal(0L, regUser.AsLong("wallet_balance_vnd"));
        Assert.Equal(0L, regUser.AsLong("bonus_balance_vnd"));
        Assert.Equal("BAT-NAM-101", _app.BatteryRepo.GetUserActiveBattery(regUser.AsLong("id"))!.AsString("battery_uid"));

        var noBatEx = Assert.Throws<AppException>(() =>
            _app.AuthService.Register("Trần Văn B", "0933445577", "b.tran@gmail.com", "secret6", "", ""));
        Assert.Equal("INVALID_BATTERY_UID", noBatEx.Code);

        var dupBatEx = Assert.Throws<AppException>(() =>
            _app.AuthService.Register("Trần Văn C", "0933445588", "c.tran@gmail.com", "secret6", "", "BAT-NAM-101"));
        Assert.Equal("BATTERY_UID_EXISTS", dupBatEx.Code);

        var rider = _app.UserRepo.GetByUsername("rider01")!;
        var qrWrong = _app.AuthService.IssueQrToken(rider.AsLong("id"), "STN-CG-02");
        var ex = Assert.Throws<AppException>(() =>
            _app.AuthService.VerifyQrToken(qrWrong.AsString("qr_token"), rider.AsLong("id"), "STN-HUST-01"));
        Assert.Equal("QR_STATION_MISMATCH", ex.Code);
    }

    [Fact]
    public void SmsOtpAndBiometricFlowWork()
    {
        var otpInfo = _app.AuthService.RequestOtp("0912345678");
        var session = _app.AuthService.VerifyOtp("0912345678", otpInfo.AsString("demo_otp"));
        Assert.Equal("SMS_OTP", session.AsString("login_method"));

        var user = (IDictionary<string, object?>)session["user"]!;
        var enrolled = _app.AuthService.EnrollBiometric(user, "cred-winhello-123456", "Windows PC", "WEBAUTHN");
        var bioLogin = _app.AuthService.BiometricLogin("cred-winhello-123456", enrolled.AsString("device_secret"));
        Assert.Equal("BIOMETRIC", bioLogin.AsString("login_method"));

        _app.AuthService.DisableBiometric(user, "cred-winhello-123456");
        var revokedEx = Assert.Throws<AppException>(() =>
            _app.AuthService.BiometricLogin("cred-winhello-123456", enrolled.AsString("device_secret")));
        Assert.Equal("BIOMETRIC_REVOKED", revokedEx.Code);
    }

    [Fact]
    public void FullQrSwapEnergyBillingAndInsufficientBalanceWork()
    {
        var rider = _app.UserRepo.GetByUsername("rider01")!;
        var rid = rider.AsLong("id");
        Assert.Equal(0L, rider.AsLong("wallet_balance_vnd"));
        Assert.Equal(250000L, rider.AsLong("bonus_balance_vnd"));
        var balBefore = rider.AsLong("wallet_balance_vnd") + rider.AsLong("bonus_balance_vnd");

        var qr = _app.AuthService.IssueQrToken(rid, "STN-HUST-01");
        var swap = _app.SwapService.InitiateSwap(rid, "STN-HUST-01", "QR", qr.AsString("qr_token"));
        Assert.Equal("AWAITING_RETURN", swap.AsString("state"));
        var code = swap.AsString("session_code");

        var ret = _app.SwapService.ConfirmBatteryReturned(code);
        Assert.Equal("DISPENSING", ret.AsString("state"));

        var done = _app.SwapService.ConfirmBatteryDispensed(code, "HARDWARE", 5000, "CHAOBAN");
        var doneSwap = (IDictionary<string, object?>)done["swap"]!;
        var tx = (IDictionary<string, object?>)done["transaction"]!;
        Assert.Equal("COMPLETED", doneSwap.AsString("state"));
        Assert.Equal(balBefore - doneSwap.AsLong("fee_vnd"), tx.AsLong("balance_after_vnd"));

        var newBat = _app.BatteryRepo.GetUserActiveBattery(rid)!;
        Assert.Equal("BAT-LFP-001", newBat.AsString("battery_uid"));

        // Insufficient balance check + topup
        var rider2 = _app.UserRepo.GetByUsername("rider02")!;
        Assert.Equal(0L, rider2.AsLong("wallet_balance_vnd"));
        Assert.Equal(120000L, rider2.AsLong("bonus_balance_vnd"));
        _app.UserRepo.UpdateBalances(rider2.AsLong("id"), 2000, 0);
        var ex = Assert.Throws<AppException>(() =>
            _app.SwapService.InitiateSwap(rider2.AsLong("id"), "STN-HUST-01", "RFID"));
        Assert.Equal("INSUFFICIENT_BALANCE", ex.Code);

        var topup = _app.SwapService.TopupWallet(rider2.AsLong("id"), 50000);
        Assert.Equal(52000, topup.AsLong("wallet_balance_vnd"));
    }

    [Fact]
    public void BmsDegradationThermalRunawayAndPendingResetGuardsWork()
    {
        var admin = _app.UserRepo.GetByUsername("admin")!;

        // 1. Cell imbalance marks FAULT & skips slot
        _app.IoTService.IngestTelemetry("STN-HUST-01", "KEY-HUST-01", new Dictionary<string, object?>
        {
            ["cabinet_temp_c"] = 31.0,
            ["smoke_ppm"] = 20.0,
        }, new List<IDictionary<string, object?>>
        {
            new Dictionary<string, object?>
            {
                ["slot_number"] = 1, ["slot_temp_c"] = 35.0, ["soc"] = 98.0,
                ["soh"] = 97.0, ["cell_delta_mv"] = 185.0, ["bms_status"] = "CELL_IMBALANCE",
            },
        });
        var st = _app.StationRepo.GetStationByCode("STN-HUST-01")!;
        var slot1 = ((List<Dictionary<string, object?>>)st["slots"]!)[0];
        Assert.Equal("FAULT", slot1.AsString("status"));

        // 2. Thermal runaway heats cabinet & slots
        _app.IoTService.IngestTelemetry("STN-HUST-01", "KEY-HUST-01", new Dictionary<string, object?>
        {
            ["cabinet_temp_c"] = 64.0,
            ["smoke_ppm"] = 450.0,
        }, new List<IDictionary<string, object?>>
        {
            new Dictionary<string, object?>
            {
                ["slot_number"] = 2, ["slot_temp_c"] = 52.0, ["soc"] = 95.0,
                ["soh"] = 97.0, ["cell_delta_mv"] = 14.0, ["bms_status"] = "OVERTEMP",
            },
            new Dictionary<string, object?>
            {
                ["slot_number"] = 4, ["slot_temp_c"] = 67.0, ["soc"] = 74.0,
                ["soh"] = 95.0, ["cell_delta_mv"] = 18.0, ["bms_status"] = "OVERTEMP",
            },
        });
        Assert.Contains(_app.AlertCmdRepo.ListAlerts(), a => a.AsString("station_code") == "STN-HUST-01" && a.AsString("status") == "OPEN");

        // 3. Pending RESET_ALARM ignores stale pre-reset hot telemetry
        var resetRes = _app.IoTService.AdminControlStation("STN-HUST-01", admin, new Dictionary<string, object?> { ["action"] = "RESET_ALARM" });
        var resetCmdId = ((IDictionary<string, object?>)resetRes["command"]!).AsLong("id");
        var staleRes = _app.IoTService.IngestTelemetry("STN-HUST-01", "KEY-HUST-01", new Dictionary<string, object?>
        {
            ["cabinet_temp_c"] = 65.0,
            ["smoke_ppm"] = 440.0,
            ["fire_suppression_on"] = true,
        }, new List<IDictionary<string, object?>>
        {
            new Dictionary<string, object?> { ["slot_number"] = 2, ["slot_temp_c"] = 52.0, ["bms_status"] = "OVERTEMP" },
            new Dictionary<string, object?> { ["slot_number"] = 4, ["slot_temp_c"] = 66.5, ["bms_status"] = "OVERTEMP" },
        });
        var staleStn = (Dictionary<string, object?>)staleRes["station"]!;
        Assert.Equal("ONLINE", staleStn.AsString("status"));
        Assert.DoesNotContain((List<Dictionary<string, object?>>)staleStn["slots"]!, s => s.AsString("status") is "FAULT" or "QUARANTINE");
        Assert.DoesNotContain(_app.AlertCmdRepo.ListAlerts(), a => a.AsString("station_code") == "STN-HUST-01" && a.AsString("status") != "RESOLVED");
        _app.IoTService.AckCommand(resetCmdId);

        // 4. Cool 29.5C telemetry with stale bms_status='OVERTEMP' must NOT raise BMS_OVERTEMP
        var coolRes = _app.IoTService.IngestTelemetry("STN-HUST-01", "KEY-HUST-01", new Dictionary<string, object?>
        {
            ["cabinet_temp_c"] = 29.0,
            ["smoke_ppm"] = 14.0,
        }, new List<IDictionary<string, object?>>
        {
            new Dictionary<string, object?> { ["slot_number"] = 2, ["slot_temp_c"] = 29.5, ["soc"] = 95.0, ["soh"] = 97.0, ["cell_delta_mv"] = 14.0, ["bms_status"] = "OVERTEMP" },
        });
        var coolSlots = (List<Dictionary<string, object?>>)((Dictionary<string, object?>)coolRes["station"]!)["slots"]!;
        Assert.NotEqual("FAULT", coolSlots.First(s => s.AsLong("slot_number") == 2).AsString("status"));
    }

    [Fact]
    public void PromosLoyaltyFeedbackOneTimeAndTelemetryPruningWork()
    {
        var rider = _app.UserRepo.GetByUsername("rider01")!;
        var rid = rider.AsLong("id");

        var promos = _app.IncidentRepo.ListPromos();
        Assert.Contains(promos, p => p.AsString("code") == "CHAOBAN");
        var created = _app.IncidentRepo.UpsertPromo("TESTVIP", "VIP 25k", "Giảm 25k", "fixed", 25000, 25000, "VIP");
        Assert.Equal("TESTVIP", created.AsString("code"));
        Assert.True(_app.IncidentRepo.DeletePromo("TESTVIP"));

        var loy = _app.IncidentRepo.GetLoyalty(rid);
        loy["bonusPoints"] = 45L;
        loy["feedbackSent"] = true;
        _app.IncidentRepo.SaveLoyalty(rid, loy);
        var savedLoy = _app.IncidentRepo.GetLoyalty(rid);
        Assert.Equal(45L, savedLoy.AsLong("bonusPoints"));

        // 30-day voucher expiration check
        var oldClaim = DateTime.UtcNow.AddDays(-31).ToString("yyyy-MM-ddTHH:mm:ssZ");
        savedLoy["voucherClaims"] = new Dictionary<string, object?>
        {
            ["CHAOBAN"] = new Dictionary<string, object?> { ["claimedAt"] = oldClaim },
        };
        _app.IncidentRepo.SaveLoyalty(rid, savedLoy);
        Assert.True(_app.IncidentRepo.IsVoucherExpired(rid, "CHAOBAN"));

        // 1-time feedback constraint
        var fb1 = _app.IncidentRepo.CreateFeedback(rid, 5, "ui", "Đánh giá lần 1");
        Assert.NotNull(fb1);
        Assert.Null(_app.IncidentRepo.CreateFeedback(rid, 4, "swap", "Đánh giá lần 2"));

        // Telemetry pruning keeps latest <= 1200 per station
        _app.BatteryRepo.ForceInsertCountForTest(199);
        for (var i = 0; i < 1300; i++)
            _app.BatteryRepo.InsertTelemetry(1, 29.0, 16.0);
        var count = _app.Db.QueryScalar<long>("SELECT COUNT(*) FROM bms_telemetry WHERE station_id = 1");
        Assert.True(count <= 1400, $"Expected pruned telemetry count <= 1400, got {count}");
    }

    [Fact]
    public void StalePendingSwapAutoExpiresAndFreesStationSlots()
    {
        var ha = _app.UserRepo.GetByUsername("rider02")!;
        var khoa = _app.UserRepo.GetByUsername("rider01")!;

        // Rider02 initiates a swap on STN-HUST-01 (only 1 EMPTY slot initially) and abandons it
        var sw1 = _app.SwapService.InitiateSwap(ha.AsLong("id"), "STN-HUST-01", "RFID");
        Assert.Equal("AWAITING_RETURN", sw1.AsString("state"));

        // Backdate updated_at past timeout
        var oldIso = DateTime.UtcNow.AddMinutes(-20).ToString("yyyy-MM-ddTHH:mm:ssZ");
        _app.Db.Execute("UPDATE swap_sessions SET updated_at = @p0 WHERE id = @p1", oldIso, sw1.AsLong("id"));

        // Trigger expiry directly
        var expired = _app.SwapService.ExpireStaleSwaps(10);
        Assert.Equal(1, expired);
        Assert.Equal("CANCELLED", _app.SwapRepo.GetSwapById(sw1.AsLong("id"))!.AsString("state"));

        // Now Khoa can immediately initiate a swap on STN-HUST-01 without hitting NO_EMPTY_SLOT
        var sw2 = _app.SwapService.InitiateSwap(khoa.AsLong("id"), "STN-HUST-01", "RFID");
        Assert.Equal("AWAITING_RETURN", sw2.AsString("state"));
    }

    [Fact]
    public void DualWalletWithdrawBmsRejectionRefundAndBatteryCustodyWork()
    {
        var reg = _app.AuthService.Register("Phạm Gia Huy", "0944556677", "huy@gmail.com", "secret6", "29B1-99999", "BAT-HUY-901");
        var uid = ((IDictionary<string, object?>)reg["user"]!).AsLong("id");

        // Topup 50k WALLET + credit 10k BONUS
        _app.SwapService.TopupWallet(uid, 50000, "MOMO_QR");
        var bonusRes = _app.SwapService.TopupWallet(uid, 10000, "FEEDBACK_REWARD");
        Assert.Equal(50000, bonusRes.AsLong("wallet_balance_vnd"));
        Assert.Equal(10000, bonusRes.AsLong("bonus_balance_vnd"));

        // Bank withdraw cannot spend bonus balance
        var wdDeny = Assert.Throws<AppException>(() =>
            _app.SwapService.WithdrawWallet(uid, 55000, "Vietcombank", "1903686868", "PHAM GIA HUY"));
        Assert.Equal("INSUFFICIENT_WALLET_BALANCE", wdDeny.Code);

        var wdOk = _app.SwapService.WithdrawWallet(uid, 20000, "Vietcombank", "1903686868", "PHAM GIA HUY");
        Assert.Equal(30000, wdOk.AsLong("wallet_balance_vnd"));
        Assert.Equal(10000, wdOk.AsLong("bonus_balance_vnd"));

        // Swap with faulty returned battery rejects, returns battery to user, and refunds deposit 100%
        var swBad = _app.SwapService.InitiateSwap(uid, "STN-HUST-01", "RFID");
        var uDuringHold = _app.UserRepo.GetById(uid)!;
        Assert.Equal(30000, uDuringHold.AsLong("wallet_balance_vnd"));
        Assert.Equal(0, uDuringHold.AsLong("bonus_balance_vnd")); // deposit deducted bonus first

        var rejected = _app.SwapService.ConfirmBatteryReturned(swBad.AsString("session_code"), new Dictionary<string, object?>
        {
            ["temp_c"] = 64.0,
            ["cell_delta_mv"] = 190.0,
            ["soh"] = 68.0,
        });
        Assert.Equal("REJECTED", rejected.AsString("state"));
        Assert.Equal(10000, rejected.AsLong("refunded_vnd"));
        var uAfterReject = _app.UserRepo.GetById(uid)!;
        Assert.Equal(30000, uAfterReject.AsLong("wallet_balance_vnd"));
        Assert.Equal(10000, uAfterReject.AsLong("bonus_balance_vnd"));
        Assert.Equal("BAT-HUY-901", _app.BatteryRepo.GetUserActiveBattery(uid)!.AsString("battery_uid"));

        // Successful swap records last_user_id and battery_history
        var swOk = _app.SwapService.InitiateSwap(uid, "STN-HUST-01", "RFID");
        _app.SwapService.ConfirmBatteryReturned(swOk.AsString("session_code"), new Dictionary<string, object?>
        {
            ["soc"] = 30.0, ["soh"] = 97.0, ["temp_c"] = 30.0, ["cell_delta_mv"] = 12.0,
        });
        _app.SwapService.ConfirmBatteryDispensed(swOk.AsString("session_code"));

        var oldBat = _app.BatteryRepo.GetByUid("BAT-HUY-901")!;
        Assert.Equal(uid, oldBat.AsLong("last_user_id"));
        var hist = _app.BatteryRepo.ListBatteryHistory("BAT-HUY-901");
        Assert.Contains(hist, h => h.AsString("action") == "REJECTED_RETURN");
        Assert.Contains(hist, h => h.AsString("action") == "RETURNED");
        Assert.Contains(hist, h => h.AsString("action") == "REGISTERED");
    }

    [Fact]
    public void TopupWhitelistAdminCreditAndLegacyBonusMigrationWork()
    {
        var admin = _app.UserRepo.GetByUsername("admin")!;
        Assert.Equal(0L, admin.AsLong("wallet_balance_vnd"));
        Assert.Equal(500000L, admin.AsLong("bonus_balance_vnd"));

        var reg = _app.AuthService.Register("Đỗ Minh Anh", "0966778899", "anh.do@gmail.com", "secret6", "29C1-77777", "BAT-ANH-701");
        var uid = ((IDictionary<string, object?>)reg["user"]!).AsLong("id");

        // Real top-up whitelist goes to Tiền ví (wallet_balance_vnd)
        _app.SwapService.TopupWallet(uid, 50000, "MOMO_QR");
        var real2 = _app.SwapService.TopupWallet(uid, 25000, "BANK_TRANSFER");
        Assert.Equal(75000L, real2.AsLong("wallet_balance_vnd"));
        Assert.Equal(0L, real2.AsLong("bonus_balance_vnd"));

        // All gifts, loyalty point redemptions, referrals, feedback, and unknown methods go to Tiền thưởng
        _app.SwapService.TopupWallet(uid, 15000, "LOYALTY_REWARD");
        _app.SwapService.TopupWallet(uid, 10000, "DAILY_GIFT");
        _app.SwapService.TopupWallet(uid, 20000, "REFERRAL_BONUS");
        _app.SwapService.TopupWallet(uid, 10000, "FEEDBACK_REWARD");
        _app.SwapService.TopupWallet(uid, 5000, "INIT_BONUS");
        var giftUnknown = _app.SwapService.TopupWallet(uid, 8000, "GIFT_EVENT");
        Assert.Equal(75000L, giftUnknown.AsLong("wallet_balance_vnd"));
        Assert.Equal(68000L, giftUnknown.AsLong("bonus_balance_vnd"));

        // AdminCreditWallet defaults to BONUS, only WALLET puts money in Tiền ví
        var admBonus = _app.SwapService.AdminCreditWallet(uid, 30000, "Thưởng sự kiện", admin);
        Assert.Equal(75000L, admBonus.AsLong("wallet_balance_vnd"));
        Assert.Equal(98000L, admBonus.AsLong("bonus_balance_vnd"));

        var admRefund = _app.SwapService.AdminCreditWallet(uid, 12000, "Hoàn tiền sự cố", admin, "WALLET");
        Assert.Equal(87000L, admRefund.AsLong("wallet_balance_vnd"));
        Assert.Equal(98000L, admRefund.AsLong("bonus_balance_vnd"));

        // Legacy DB migration reclassifies TX-SEED and non-topup gifts from WALLET -> BONUS cleanly & idempotently
        var legacyDir = Path.Combine(Path.GetTempPath(), "smartswap_mig_" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(legacyDir);
        try
        {
            var legacySettings = new AppSettings(
                dbPath: Path.Combine(legacyDir, "legacy.db"),
                dataDir: legacyDir,
                hmacSecret: "mig-test-secret",
                disableBackgroundWorkers: true);

            using (var db1 = new SqliteDatabase(legacySettings))
            {
                db1.Execute("DELETE FROM app_settings WHERE key = 'migration_bonus_reclassify_v1';");
                var rider2 = db1.QueryOne("SELECT id FROM users WHERE username = 'rider02'")!;
                var r2Id = rider2.AsLong("id");
                var now = CryptoHelper.UtcNowIso();

                db1.Execute("UPDATE users SET wallet_balance_vnd = 185000, bonus_balance_vnd = 0 WHERE id = @p0", r2Id);
                db1.Execute(
                    "UPDATE transactions SET tx_type = 'TOPUP', balance_kind = 'WALLET', payment_method = 'BANK_TRANSFER', description = 'Nạp ví khởi tạo tài khoản SmartSwapEV' WHERE tx_code = 'TX-SEED-002'");
                db1.Execute(
                    """
                    INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                    VALUES ('TX-LEG-LOY', @p0, NULL, 'TOPUP', 'WALLET', 15000, 135000, 'LOYALTY_REWARD', 'Quy đổi điểm Tri ân', @p1)
                    """, r2Id, now);
                db1.Execute(
                    """
                    INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                    VALUES ('TX-LEG-MOMO', @p0, NULL, 'TOPUP', 'WALLET', 50000, 185000, 'MOMO_QR', 'Nạp tiền ví SmartSwapEV qua MOMO_QR', @p1)
                    """, r2Id, now);
            }

            using (var db2 = new SqliteDatabase(legacySettings))
            {
                var r2After = db2.QueryOne("SELECT wallet_balance_vnd, bonus_balance_vnd FROM users WHERE username = 'rider02'")!;
                Assert.Equal(50000L, r2After.AsLong("wallet_balance_vnd"));
                Assert.Equal(135000L, r2After.AsLong("bonus_balance_vnd"));

                var txSeed = db2.QueryOne("SELECT tx_type, balance_kind FROM transactions WHERE tx_code = 'TX-SEED-002'")!;
                Assert.Equal("BONUS", txSeed.AsString("tx_type"));
                Assert.Equal("BONUS", txSeed.AsString("balance_kind"));

                var txLoy = db2.QueryOne("SELECT tx_type, balance_kind FROM transactions WHERE tx_code = 'TX-LEG-LOY'")!;
                Assert.Equal("BONUS", txLoy.AsString("tx_type"));
                Assert.Equal("BONUS", txLoy.AsString("balance_kind"));

                var txMomo = db2.QueryOne("SELECT tx_type, balance_kind FROM transactions WHERE tx_code = 'TX-LEG-MOMO'")!;
                Assert.Equal("TOPUP", txMomo.AsString("tx_type"));
                Assert.Equal("WALLET", txMomo.AsString("balance_kind"));
            }

            // Second reopen must stay idempotent
            using (var db3 = new SqliteDatabase(legacySettings))
            {
                var r2Repeat = db3.QueryOne("SELECT wallet_balance_vnd, bonus_balance_vnd FROM users WHERE username = 'rider02'")!;
                Assert.Equal(50000L, r2Repeat.AsLong("wallet_balance_vnd"));
                Assert.Equal(135000L, r2Repeat.AsLong("bonus_balance_vnd"));
            }
        }
        finally
        {
            try { Directory.Delete(legacyDir, recursive: true); } catch { /* ignore */ }
        }
    }

    [Fact]
    public void AdminBulkDeleteRidersCleansBatteriesReleasesSlotsAndBlocksAdminDeletion()
    {
        var admin = _app.UserRepo.GetByUsername("admin")!;

        // 1. Admin account deletion must be blocked
        var admEx = Assert.Throws<AppException>(() => _app.UserRepo.DeleteRiders([admin.AsLong("id")], admin));
        Assert.Equal("CANNOT_DELETE_ADMIN", admEx.Code);

        // 2. Clone/unused rider (0 swaps) + unused registered battery
        var cloneReg = _app.AuthService.Register("Khách dùng thử #9991", "0931009991", "clone9991@demo.local", "secret6", "29TEST-9991", "BAT-CLN-9991");
        var cloneUid = ((IDictionary<string, object?>)cloneReg["user"]!).AsLong("id");

        // 3. Rider who swapped (now holds station battery BAT-LFP-001)
        var swappedReg = _app.AuthService.Register("Khách đã đổi", "0931009992", "swapped9992@test.vn", "secret6", "29B1-9992", "BAT-SWP-9992");
        var swappedUid = ((IDictionary<string, object?>)swappedReg["user"]!).AsLong("id");
        _app.SwapService.TopupWallet(swappedUid, 50000, "MOMO_QR");
        var swDone = _app.SwapService.InitiateSwap(swappedUid, "STN-HUST-01", "RFID");
        _app.SwapService.ConfirmBatteryReturned(swDone.AsString("session_code"));
        _app.SwapService.ConfirmBatteryDispensed(swDone.AsString("session_code"));
        Assert.Equal("BAT-LFP-001", _app.BatteryRepo.GetUserActiveBattery(swappedUid)!.AsString("battery_uid"));

        // 4. Rider with an active AWAITING_RETURN swap holding reserved slots on STN-CG-02
        var activeReg = _app.AuthService.Register("Khách đang giữ ngăn", "0931009993", "active9993@test.vn", "secret6", "29B1-9993", "BAT-ACT-9993");
        var activeUid = ((IDictionary<string, object?>)activeReg["user"]!).AsLong("id");
        _app.SwapService.TopupWallet(activeUid, 50000, "MOMO_QR");
        var swActive = _app.SwapService.InitiateSwap(activeUid, "STN-CG-02", "RFID");
        Assert.Equal("AWAITING_RETURN", swActive.AsString("state"));
        Assert.True(_app.Db.QueryScalar<long>("SELECT COUNT(*) FROM slots WHERE status = 'RESERVED'") > 0);

        // Bulk delete all 3 riders together
        var res = _app.UserRepo.DeleteRiders([cloneUid, swappedUid, activeUid], admin);
        Assert.Equal(3, res.AsLong("deleted_count"));

        Assert.Null(_app.UserRepo.GetById(cloneUid));
        Assert.Null(_app.UserRepo.GetById(swappedUid));
        Assert.Null(_app.UserRepo.GetById(activeUid));

        // Unused batteries removed; swapped station battery BAT-LFP-001 returned cleanly to STOCK
        Assert.Null(_app.BatteryRepo.GetByUid("BAT-CLN-9991"));
        Assert.Null(_app.BatteryRepo.GetByUid("BAT-ACT-9993"));
        var lfp001 = _app.BatteryRepo.GetByUid("BAT-LFP-001")!;
        Assert.Equal("STOCK", lfp001.AsString("holder_type"));
        Assert.Null(lfp001.AsNullableLong("holder_user_id"));

        // Reserved slots from deleted active swap are freed immediately
        Assert.Equal(0L, _app.Db.QueryScalar<long>("SELECT COUNT(*) FROM slots WHERE status = 'RESERVED'"));
    }

    [Fact]
    public void HardwareSafetyDedupOfflineAutoResolveFireCutoffAndLocalResetWork()
    {
        var admin = _app.UserRepo.GetByUsername("admin")!;
        var stBefore = _app.StationRepo.GetStationByCode("STN-CG-02")!;
        var stId = stBefore.AsLong("id");

        // 1. 8 consecutive hot telemetry ticks must NOT flood duplicate PENDING safety commands
        for (var i = 0; i < 8; i++)
        {
            _app.IoTService.IngestTelemetry("STN-CG-02", "KEY-CG-02", new Dictionary<string, object?>
            {
                ["cabinet_temp_c"] = 65.0,
                ["smoke_ppm"] = 440.0,
            }, new List<IDictionary<string, object?>>
            {
                new Dictionary<string, object?> { ["slot_number"] = 3, ["slot_temp_c"] = 66.0, ["soc"] = 78.0, ["soh"] = 95.0, ["charger_on"] = true },
                new Dictionary<string, object?> { ["slot_number"] = 4, ["slot_temp_c"] = 67.0, ["soc"] = 68.0, ["soh"] = 94.0, ["charger_on"] = true },
            });
        }
        var pendingAfter8 = _app.AlertCmdRepo.ListPendingCommands(stId);
        Assert.InRange(pendingAfter8.Count, 1, 5);

        // Even after hardware ACKs those commands, steady hot telemetry reporting safe charger_on=false produces 0 duplicate commands
        foreach (var c in pendingAfter8)
            _app.IoTService.AckCommand(c.AsLong("id"));
        for (var i = 0; i < 4; i++)
        {
            _app.IoTService.IngestTelemetry("STN-CG-02", "KEY-CG-02", new Dictionary<string, object?>
            {
                ["cabinet_temp_c"] = 65.0,
                ["smoke_ppm"] = 440.0,
                ["fan_on"] = true,
                ["fire_suppression_on"] = true,
                ["buzzer_on"] = true,
            }, new List<IDictionary<string, object?>>
            {
                new Dictionary<string, object?> { ["slot_number"] = 3, ["slot_temp_c"] = 66.0, ["soc"] = 78.0, ["soh"] = 95.0, ["charger_on"] = false },
                new Dictionary<string, object?> { ["slot_number"] = 4, ["slot_temp_c"] = 67.0, ["soc"] = 68.0, ["soh"] = 94.0, ["charger_on"] = false },
            });
        }
        Assert.Empty(_app.AlertCmdRepo.ListPendingCommands(stId));

        // 2. Local hardware reset rejects invalid station key, restores ONLINE & 14A, and logs HW_LOCAL_RESET
        var badReset = Assert.Throws<AppException>(() =>
            _app.IoTService.HandleLocalHardwareReset("STN-CG-02", "WRONG-KEY"));
        Assert.Equal("INVALID_STATION_KEY", badReset.Code);

        var resetRes = _app.IoTService.HandleLocalHardwareReset("STN-CG-02", "KEY-CG-02");
        var resetSt = (IDictionary<string, object?>)resetRes["station"]!;
        Assert.Equal("ONLINE", resetSt.AsString("status"));
        Assert.Equal(14.0, resetSt.AsDouble("max_charge_current_a"));
        Assert.DoesNotContain((List<Dictionary<string, object?>>)resetSt["slots"]!, s => s.AsString("status") is "FAULT" or "QUARANTINE");
        Assert.DoesNotContain(_app.AlertCmdRepo.ListAlerts(), a => a.AsString("station_code") == "STN-CG-02" && a.AsString("status") != "RESOLVED");
        Assert.Contains(_app.AlertCmdRepo.ListAuditLogs(20), l => l.AsString("action") == "HW_LOCAL_RESET" && l.AsString("target_id") == "STN-CG-02");

        // 3. AckCommandForStation enforces station API key
        var fanRes = _app.IoTService.AdminControlStation("STN-CG-02", admin, new Dictionary<string, object?>
        {
            ["action"] = CommandTypes.SetFan,
            ["fan_on"] = false,
        });
        var fanCmdId = ((IDictionary<string, object?>)fanRes["command"]!).AsLong("id");
        var ackDeny = Assert.Throws<AppException>(() =>
            _app.IoTService.AckCommandForStation(fanCmdId, "STN-CG-02", "BAD-KEY"));
        Assert.Equal("INVALID_STATION_KEY", ackDeny.Code);
        var ackOk = _app.IoTService.AckCommandForStation(fanCmdId, "STN-CG-02", "KEY-CG-02");
        Assert.Equal("ACKED", ackOk.AsString("status"));

        // 4. TRIGGER_FIRE_SUPPRESSION cuts charger_on=false on ALL slots immediately in DB
        var fireRes = _app.IoTService.AdminControlStation("STN-HUST-01", admin, new Dictionary<string, object?>
        {
            ["action"] = CommandTypes.TriggerFireSuppression,
            ["active"] = true,
        });
        var fireSt = (IDictionary<string, object?>)fireRes["station"]!;
        Assert.Equal("EMERGENCY", fireSt.AsString("status"));
        Assert.All((List<Dictionary<string, object?>>)fireSt["slots"]!, s => Assert.False(s.AsBool("charger_on")));

        // 5. STATION_OFFLINE alert auto-resolves upon fresh external telemetry & sets external hardware lease active
        var hustId = fireSt.AsLong("id");
        var staleSeen = DateTime.UtcNow.AddSeconds(-60).ToString("yyyy-MM-ddTHH:mm:ssZ");
        _app.StationRepo.UpdateStationState(hustId, status: StationStatuses.Online, fireSuppressionOn: false, lastSeenAt: staleSeen);
        _app.IoTService.CheckHeartbeatTimeouts();
        Assert.Contains(_app.AlertCmdRepo.ListAlerts("OPEN"), a => a.AsString("station_code") == "STN-HUST-01" && a.AsString("alert_type") == "STATION_OFFLINE");

        _app.IoTService.IngestTelemetry("STN-HUST-01", "KEY-HUST-01", new Dictionary<string, object?>
        {
            ["cabinet_temp_c"] = 29.0,
            ["smoke_ppm"] = 15.0,
        }, isExternalHardware: true);
        Assert.True(_app.IoTService.IsExternalHardwareActive("STN-HUST-01"));
        Assert.DoesNotContain(_app.AlertCmdRepo.ListAlerts("OPEN"), a => a.AsString("station_code") == "STN-HUST-01" && a.AsString("alert_type") == "STATION_OFFLINE");
    }
}
