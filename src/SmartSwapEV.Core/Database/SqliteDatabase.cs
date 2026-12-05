using Microsoft.Data.Sqlite;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Database;

/// <summary>
/// Thread-safe SQLite database connection manager, schema initialization, migrations, and initial seed data.
/// Fully compatible with existing Python SmartSwapEV SQLite databases on /data.
/// </summary>
public sealed class SqliteDatabase : IDisposable
{
    private const string SchemaSql = """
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
            bonus_balance_vnd INTEGER NOT NULL DEFAULT 0,
            battery_registered_once INTEGER NOT NULL DEFAULT 0,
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
            last_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            last_swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL,
            last_returned_at TEXT,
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
            deposit_vnd INTEGER NOT NULL DEFAULT 0,
            deposit_bonus_vnd INTEGER NOT NULL DEFAULT 0,
            deposit_wallet_vnd INTEGER NOT NULL DEFAULT 0,
            rejection_reason TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tx_code TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL,
            tx_type TEXT NOT NULL CHECK (tx_type IN ('SWAP_PAYMENT', 'TOPUP', 'REFUND', 'WITHDRAW', 'BONUS', 'SWAP_DEPOSIT')),
            balance_kind TEXT NOT NULL DEFAULT 'WALLET',
            amount_vnd INTEGER NOT NULL,
            balance_after_vnd INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS battery_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            battery_id INTEGER NOT NULL REFERENCES batteries(id) ON DELETE CASCADE,
            battery_uid TEXT NOT NULL,
            user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL,
            station_id INTEGER REFERENCES stations(id) ON DELETE SET NULL,
            slot_number INTEGER,
            action TEXT NOT NULL CHECK (action IN ('REGISTERED', 'RETURNED', 'DISPENSED', 'REJECTED_RETURN')),
            soc REAL,
            soh REAL,
            temp_c REAL,
            cell_delta_mv REAL,
            bms_status TEXT NOT NULL DEFAULT 'OK',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_battery_history_bat
            ON battery_history(battery_id, id DESC);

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
        """;

    public string DbPath { get; }
    public AppSettings Settings { get; }
    public object SyncRoot { get; } = new();
    private readonly SqliteConnection _conn;
    private int _txDepth;

    public SqliteDatabase(AppSettings settings)
    {
        Settings = settings;
        DbPath = settings.DbPath;
        var dir = Path.GetDirectoryName(DbPath);
        if (!string.IsNullOrEmpty(dir))
            Directory.CreateDirectory(dir);

        var csb = new SqliteConnectionStringBuilder
        {
            DataSource = DbPath,
            Mode = SqliteOpenMode.ReadWriteCreate,
            Pooling = false,
            DefaultTimeout = 10,
        };
        _conn = new SqliteConnection(csb.ToString());
        _conn.Open();

        lock (SyncRoot)
        {
            if (!settings.DisableWal)
                Execute("PRAGMA journal_mode=WAL;");
            Execute("PRAGMA foreign_keys=ON;");
            Execute("PRAGMA synchronous=NORMAL;");
            Execute("PRAGMA busy_timeout=5000;");

            InitSchema();
            MigrateSchema();
            SeedInitialData();
            SeedDefaultPromos();
            BackfillDemoEmails();
            MigrateAdminCredentials();
            MigrateLegacyBonusBalances();
        }
    }

    public T QueryScalar<T>(string sql, params object?[] args)
    {
        lock (SyncRoot)
        {
            using var cmd = CreateCommand(sql, args);
            var raw = cmd.ExecuteScalar();
            if (raw is null or DBNull)
                return default!;
            return (T)Convert.ChangeType(raw, typeof(T));
        }
    }

    public int Execute(string sql, params object?[] args)
    {
        lock (SyncRoot)
        {
            using var cmd = CreateCommand(sql, args);
            return cmd.ExecuteNonQuery();
        }
    }

    public long ExecuteInsert(string sql, params object?[] args)
    {
        lock (SyncRoot)
        {
            using var cmd = CreateCommand(sql, args);
            cmd.ExecuteNonQuery();
            using var idCmd = CreateCommand("SELECT last_insert_rowid();");
            return Convert.ToInt64(idCmd.ExecuteScalar());
        }
    }

    public List<Dictionary<string, object?>> QueryList(string sql, params object?[] args)
    {
        lock (SyncRoot)
        {
            using var cmd = CreateCommand(sql, args);
            using var reader = cmd.ExecuteReader();
            var list = new List<Dictionary<string, object?>>();
            while (reader.Read())
                list.Add(ReadRow(reader));
            return list;
        }
    }

    public Dictionary<string, object?>? QueryOne(string sql, params object?[] args)
    {
        lock (SyncRoot)
        {
            using var cmd = CreateCommand(sql, args);
            using var reader = cmd.ExecuteReader();
            return reader.Read() ? ReadRow(reader) : null;
        }
    }

    public void RunInTransaction(Action action)
    {
        lock (SyncRoot)
        {
            var isOutermost = _txDepth == 0;
            if (isOutermost)
                Execute("BEGIN");
            _txDepth++;
            try
            {
                action();
                _txDepth--;
                if (isOutermost)
                    Execute("COMMIT");
            }
            catch
            {
                _txDepth--;
                if (isOutermost)
                {
                    try { Execute("ROLLBACK"); } catch { /* ignore */ }
                }
                throw;
            }
        }
    }

    private SqliteCommand CreateCommand(string sql, params object?[] args)
    {
        var cmd = _conn.CreateCommand();
        cmd.CommandText = sql;
        for (var i = 0; i < args.Length; i++)
        {
            var val = args[i];
            object dbVal = val switch
            {
                null => DBNull.Value,
                bool b => b ? 1L : 0L,
                _ => val,
            };
            cmd.Parameters.AddWithValue($"@p{i}", dbVal);
        }
        return cmd;
    }

    private static Dictionary<string, object?> ReadRow(SqliteDataReader reader)
    {
        var row = new Dictionary<string, object?>(reader.FieldCount, StringComparer.Ordinal);
        for (var i = 0; i < reader.FieldCount; i++)
        {
            var val = reader.IsDBNull(i) ? null : reader.GetValue(i);
            row[reader.GetName(i)] = val;
        }
        return row;
    }

    private void InitSchema() => Execute(SchemaSql);

    private void MigrateSchema()
    {
        var userCols = QueryList("PRAGMA table_info(users);").Select(r => r.AsString("name")).ToHashSet();
        if (!userCols.Contains("email"))
            Execute("ALTER TABLE users ADD COLUMN email TEXT;");
        if (!userCols.Contains("bonus_balance_vnd"))
            Execute("ALTER TABLE users ADD COLUMN bonus_balance_vnd INTEGER NOT NULL DEFAULT 0;");
        if (!userCols.Contains("battery_registered_once"))
            Execute("ALTER TABLE users ADD COLUMN battery_registered_once INTEGER NOT NULL DEFAULT 0;");

        Execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(LOWER(email)) WHERE email IS NOT NULL AND email <> '';");
        Execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone ON users(phone) WHERE phone <> '';");
        Execute("UPDATE users SET battery_registered_once = 1 WHERE battery_registered_once = 0 AND EXISTS (SELECT 1 FROM batteries b WHERE b.holder_user_id = users.id);");

        var stnCols = QueryList("PRAGMA table_info(stations);").Select(r => r.AsString("name")).ToHashSet();
        if (!stnCols.Contains("max_charge_current_a"))
            Execute("ALTER TABLE stations ADD COLUMN max_charge_current_a REAL NOT NULL DEFAULT 14.0;");

        var batCols = QueryList("PRAGMA table_info(batteries);").Select(r => r.AsString("name")).ToHashSet();
        if (!batCols.Contains("last_user_id"))
            Execute("ALTER TABLE batteries ADD COLUMN last_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;");
        if (!batCols.Contains("last_swap_session_id"))
            Execute("ALTER TABLE batteries ADD COLUMN last_swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL;");
        if (!batCols.Contains("last_returned_at"))
            Execute("ALTER TABLE batteries ADD COLUMN last_returned_at TEXT;");
        Execute("UPDATE batteries SET last_user_id = holder_user_id WHERE holder_user_id IS NOT NULL AND last_user_id IS NULL;");

        var swCols = QueryList("PRAGMA table_info(swap_sessions);").Select(r => r.AsString("name")).ToHashSet();
        if (!swCols.Contains("deposit_vnd"))
            Execute("ALTER TABLE swap_sessions ADD COLUMN deposit_vnd INTEGER NOT NULL DEFAULT 0;");
        if (!swCols.Contains("deposit_bonus_vnd"))
            Execute("ALTER TABLE swap_sessions ADD COLUMN deposit_bonus_vnd INTEGER NOT NULL DEFAULT 0;");
        if (!swCols.Contains("deposit_wallet_vnd"))
            Execute("ALTER TABLE swap_sessions ADD COLUMN deposit_wallet_vnd INTEGER NOT NULL DEFAULT 0;");
        if (!swCols.Contains("rejection_reason"))
            Execute("ALTER TABLE swap_sessions ADD COLUMN rejection_reason TEXT NOT NULL DEFAULT '';");

        var txCols = QueryList("PRAGMA table_info(transactions);").Select(r => r.AsString("name")).ToHashSet();
        var txSql = QueryOne("SELECT sql FROM sqlite_master WHERE type='table' AND name='transactions'")?.AsString("sql") ?? "";
        if (!txSql.Contains("'WITHDRAW'", StringComparison.Ordinal) || !txCols.Contains("balance_kind"))
        {
            Execute("PRAGMA foreign_keys=OFF;");
            try
            {
                RunInTransaction(() =>
                {
                    Execute("DROP TABLE IF EXISTS transactions_new;");
                    Execute("""
                        CREATE TABLE transactions_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            tx_code TEXT NOT NULL UNIQUE,
                            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                            swap_session_id INTEGER REFERENCES swap_sessions(id) ON DELETE SET NULL,
                            tx_type TEXT NOT NULL CHECK (tx_type IN ('SWAP_PAYMENT', 'TOPUP', 'REFUND', 'WITHDRAW', 'BONUS', 'SWAP_DEPOSIT')),
                            balance_kind TEXT NOT NULL DEFAULT 'WALLET',
                            amount_vnd INTEGER NOT NULL,
                            balance_after_vnd INTEGER NOT NULL,
                            payment_method TEXT NOT NULL,
                            description TEXT NOT NULL,
                            created_at TEXT NOT NULL
                        );
                        """);
                    var kindExpr = txCols.Contains("balance_kind") ? "COALESCE(balance_kind, 'WALLET')" : "'WALLET'";
                    Execute($"""
                        INSERT INTO transactions_new (id, tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                        SELECT id, tx_code, user_id, swap_session_id, tx_type, {kindExpr}, amount_vnd, balance_after_vnd, payment_method, description, created_at
                        FROM transactions;
                        """);
                    Execute("DROP TABLE transactions;");
                    Execute("ALTER TABLE transactions_new RENAME TO transactions;");
                });
            }
            finally
            {
                Execute("PRAGMA foreign_keys=ON;");
            }
        }
    }

    private void SeedDefaultPromos()
    {
        var now = CryptoHelper.UtcNowIso();
        var defaults = new (string Code, string Title, string Desc, string Type, int Val, int Max, string Tag)[]
        {
            ("CHAOBAN", "Chào bạn mới — Giảm 10.000đ", "Áp dụng cho mọi lượt đổi pin tại tất cả trạm SmartSwapEV", "fixed", 10000, 10000, "Mới"),
            ("XANH2026", "Sống xanh 2026 — Giảm 20%", "Giảm 20% (tối đa 15.000đ) · Tri ân khách hàng sử dụng năng lượng sạch", "pct", 20, 15000, "Hot"),
            ("TRIAN50", "Tri ân đặc biệt — Giảm 50%", "Giảm 50% (tối đa 20.000đ) cho lần đổi pin tiếp theo", "pct", 50, 20000, "VIP"),
            ("GIOCAO", "Khung giờ vàng — Giảm 8.000đ", "Ưu đãi cố định 8.000đ khi đổi pin giờ trưa hoặc tối", "fixed", 8000, 8000, "Ngày"),
        };

        foreach (var p in defaults)
        {
            Execute(
                """
                INSERT OR IGNORE INTO promos (
                    code, title, description, promo_type, value, max_discount_vnd, tag, builtin, created_at
                ) VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6, 1, @p7)
                """,
                p.Code, p.Title, p.Desc, p.Type, p.Val, p.Max, p.Tag, now);
        }
    }

    private void BackfillDemoEmails()
    {
        var map = new Dictionary<string, string>
        {
            ["admin"] = "admin@gmail.com",
            ["rider01"] = "khoa.nguyen@gmail.com",
            ["rider02"] = "ha.tran@gmail.com",
        };
        foreach (var (username, email) in map)
        {
            Execute(
                "UPDATE users SET email = @p0 WHERE username = @p1 AND (email IS NULL OR email = '')",
                email, username);
        }
    }

    private void MigrateAdminCredentials()
    {
        var row = QueryOne("SELECT * FROM users WHERE username = 'admin'");
        if (row is null)
            return;
        var email = row.AsString("email");
        var id = row.AsLong("id");
        if (string.IsNullOrEmpty(email) || email == "admin@smartswapev.vn")
            Execute("UPDATE users SET email = 'admin@gmail.com' WHERE id = @p0", id);

        var storedHash = row.AsString("password_hash");
        if (CryptoHelper.VerifyPassword("admin123", storedHash, Settings.Pbkdf2Iterations))
        {
            var newHash = CryptoHelper.HashPassword("admin", iterations: Settings.Pbkdf2Iterations);
            Execute("UPDATE users SET password_hash = @p0 WHERE id = @p1", newHash, id);
        }

        if (!string.IsNullOrEmpty(Settings.AdminPasswordOverride))
        {
            var envHash = CryptoHelper.HashPassword(Settings.AdminPasswordOverride, iterations: Settings.Pbkdf2Iterations);
            Execute("UPDATE users SET password_hash = @p0 WHERE id = @p1", envHash, id);
        }
    }

    private void MigrateLegacyBonusBalances()
    {
        if (QueryOne("SELECT value FROM app_settings WHERE key = 'migration_bonus_reclassify_v1'")?.AsString("value") == "1")
            return;

        var validWalletMethods = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "MOMO_QR", "ZALOPAY", "BANK_TRANSFER", "VISA_CARD", "VNPAY", "VNPAY_QR", "CARD", "NAPAS",
            "BMS_REJECT_REFUND", "CANCEL_REFUND", "EXPIRE_REFUND", "OVERPAY_REFUND", "ADMIN_REFUND",
        };
        var giftKeywords = new[]
        {
            "khởi tạo", "tặng", "thưởng", "đổi điểm", "quy đổi điểm", "chào mừng", "dùng thử",
        };

        RunInTransaction(() =>
        {
            var rows = QueryList(
                "SELECT id, user_id, tx_code, amount_vnd, payment_method, description FROM transactions WHERE amount_vnd > 0 AND balance_kind = 'WALLET'");

            var matchedRows = new List<(long Id, long UserId, string TxCode, long AmountVnd)>();
            var giftByUser = new Dictionary<long, long>();

            foreach (var row in rows)
            {
                var id = row.AsLong("id");
                var userId = row.AsLong("user_id");
                var txCode = row.AsString("tx_code");
                var amt = row.AsLong("amount_vnd");
                var method = row.AsString("payment_method");
                var desc = row.AsString("description");

                var isSeedCode = txCode is "TX-SEED-001" or "TX-SEED-002";
                var isNonTopupMethod = !validWalletMethods.Contains(method);
                var hasGiftKeyword = giftKeywords.Any(kw => desc.Contains(kw, StringComparison.OrdinalIgnoreCase));

                if (isSeedCode || isNonTopupMethod || hasGiftKeyword)
                {
                    matchedRows.Add((id, userId, txCode, amt));
                    giftByUser[userId] = giftByUser.TryGetValue(userId, out var prev) ? prev + amt : amt;
                }
            }

            foreach (var (userId, giftSum) in giftByUser)
            {
                var u = QueryOne("SELECT wallet_balance_vnd, bonus_balance_vnd FROM users WHERE id = @p0", userId);
                if (u is null) continue;
                var curWallet = u.AsLong("wallet_balance_vnd");
                var curBonus = u.AsLong("bonus_balance_vnd");
                var moveAmt = Math.Min(curWallet, giftSum);
                if (moveAmt > 0)
                    Execute("UPDATE users SET wallet_balance_vnd = @p0, bonus_balance_vnd = @p1 WHERE id = @p2", curWallet - moveAmt, curBonus + moveAmt, userId);
            }

            foreach (var m in matchedRows)
            {
                if (m.TxCode is "TX-SEED-001" or "TX-SEED-002")
                {
                    Execute(
                        "UPDATE transactions SET tx_type = 'BONUS', balance_kind = 'BONUS', payment_method = 'INIT_BONUS', description = 'Tiền thưởng khởi tạo tài khoản SmartSwapEV' WHERE id = @p0",
                        m.Id);
                }
                else
                {
                    Execute("UPDATE transactions SET tx_type = 'BONUS', balance_kind = 'BONUS' WHERE id = @p0", m.Id);
                }
            }

            var adminRow = QueryOne("SELECT id, wallet_balance_vnd, bonus_balance_vnd FROM users WHERE username = 'admin'");
            if (adminRow is not null)
            {
                var admId = adminRow.AsLong("id");
                var admWal = adminRow.AsLong("wallet_balance_vnd");
                var admBonus = adminRow.AsLong("bonus_balance_vnd");
                var realTopups = QueryScalar<long>(
                    "SELECT COUNT(*) FROM transactions WHERE user_id = @p0 AND tx_type = 'TOPUP' AND balance_kind = 'WALLET'",
                    admId);
                if (admWal > 0 && realTopups == 0)
                    Execute("UPDATE users SET wallet_balance_vnd = 0, bonus_balance_vnd = @p0 WHERE id = @p1", admBonus + admWal, admId);
            }

            Execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES ('migration_bonus_reclassify_v1', '1');");
        });
    }

    private void SeedInitialData()
    {
        var existingUsers = QueryScalar<long>("SELECT COUNT(*) FROM users");
        if (existingUsers > 0)
            return;

        var now = CryptoHelper.UtcNowIso();
        var iters = Settings.Pbkdf2Iterations;
        RunInTransaction(() =>
        {
            var adminId = ExecuteInsert(
                """
                INSERT INTO users (username, password_hash, full_name, role, rfid_uid, phone, vehicle_plate, wallet_balance_vnd, bonus_balance_vnd, created_at)
                VALUES ('admin', @p0, 'Quản trị viên Hệ thống', 'ADMIN', 'RFID-ADM-0001', '0901000001', '29A-000.01', 0, 500000, @p1)
                """,
                CryptoHelper.HashPassword("admin", iterations: iters), now);
            _ = adminId;

            var rider01Id = ExecuteInsert(
                """
                INSERT INTO users (username, password_hash, full_name, role, rfid_uid, phone, vehicle_plate, wallet_balance_vnd, bonus_balance_vnd, battery_registered_once, created_at)
                VALUES ('rider01', @p0, 'Nguyễn Minh Khoa', 'RIDER', 'A1B2C3D4', '0912345678', '29MD1-568.79', 0, 250000, 1, @p1)
                """,
                CryptoHelper.HashPassword("rider123", iterations: iters), now);

            var rider02Id = ExecuteInsert(
                """
                INSERT INTO users (username, password_hash, full_name, role, rfid_uid, phone, vehicle_plate, wallet_balance_vnd, bonus_balance_vnd, battery_registered_once, created_at)
                VALUES ('rider02', @p0, 'Trần Thu Hà', 'RIDER', 'E5F60718', '0987654321', '29MD2-123.45', 0, 120000, 1, @p1)
                """,
                CryptoHelper.HashPassword("rider123", iterations: iters), now);

            var stn1Id = ExecuteInsert(
                """
                INSERT INTO stations (station_code, name, address, lat, lng, api_key, status, cabinet_temp_c, smoke_ppm, fan_on, fire_suppression_on, buzzer_on, last_seen_at, created_at)
                VALUES ('STN-HUST-01', 'Trạm Đổi Pin Bách Khoa — Cổng Parabol', 'Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội', 21.0070, 105.8431, 'KEY-HUST-01', 'ONLINE', 29.2, 18.0, 0, 0, 0, @p0, @p0)
                """, now);

            var stn2Id = ExecuteInsert(
                """
                INSERT INTO stations (station_code, name, address, lat, lng, api_key, status, cabinet_temp_c, smoke_ppm, fan_on, fire_suppression_on, buzzer_on, last_seen_at, created_at)
                VALUES ('STN-CG-02', 'Trạm Đổi Pin Cầu Giấy — Xuân Thủy', '144 Xuân Thủy, Cầu Giấy, Hà Nội', 21.0368, 105.7826, 'KEY-CG-02', 'ONLINE', 28.5, 16.0, 0, 0, 0, @p0, @p0)
                """, now);

            foreach (var stnId in new[] { stn1Id, stn2Id })
            {
                Execute(
                    """
                    INSERT INTO safety_rules (
                        station_id, max_temp_warn, max_temp_crit, max_smoke_warn, max_smoke_crit,
                        min_soh_healthy, max_cell_delta_mv, min_soc_ready, swap_base_fee_vnd, price_per_kwh_vnd, updated_at
                    ) VALUES (@p0, 48.0, 60.0, 200.0, 380.0, 75.0, 120.0, 80.0, @p1, @p2, @p3)
                    """,
                    stnId, AppSettings.DefaultSwapBaseFeeVnd, AppSettings.DefaultPricePerKwhVnd, now);
            }

            var batSeeds = new (string Uid, double Soc, double Soh, double V, double A, double T, double Dv, long Cyc, string Bms, string Holder, long? HolderUser)[]
            {
                ("BAT-LFP-001", 98.0, 98.0, 67.1, 0.0, 29.0, 10.0, 34, "OK", "SLOT", null),
                ("BAT-LFP-002", 95.0, 97.0, 66.8, 0.0, 29.4, 12.0, 41, "OK", "SLOT", null),
                ("BAT-LFP-003", 92.0, 96.0, 66.5, 0.0, 30.1, 14.0, 56, "OK", "SLOT", null),
                ("BAT-LFP-004", 74.0, 95.0, 64.9, 12.5, 34.2, 16.0, 62, "OK", "SLOT", null),
                ("BAT-LFP-005", 66.0, 97.0, 64.2, 14.0, 35.0, 15.0, 29, "OK", "SLOT", null),
                ("BAT-LFP-006", 100.0, 99.0, 67.3, 0.0, 28.4, 9.0, 19, "OK", "SLOT", null),
                ("BAT-LFP-007", 94.0, 96.0, 66.7, 0.0, 29.1, 13.0, 48, "OK", "SLOT", null),
                ("BAT-LFP-008", 78.0, 95.0, 65.1, 11.8, 33.8, 17.0, 70, "OK", "SLOT", null),
                ("BAT-LFP-009", 68.0, 94.0, 64.4, 13.5, 34.6, 18.0, 81, "OK", "SLOT", null),
                ("BAT-LFP-010", 96.0, 98.0, 66.9, 0.0, 27.5, 11.0, 25, "OK", "STOCK", null),
                ("BAT-LFP-011", 18.0, 96.0, 59.8, 0.0, 31.0, 19.0, 65, "OK", "USER", rider01Id),
                ("BAT-LFP-012", 24.0, 94.0, 60.4, 0.0, 30.5, 21.0, 74, "OK", "USER", rider02Id),
            };

            var batIds = new Dictionary<string, long>();
            foreach (var b in batSeeds)
            {
                var id = ExecuteInsert(
                    """
                    INSERT INTO batteries (
                        battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh,
                        voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status,
                        holder_type, holder_user_id, last_user_id, updated_at
                    ) VALUES (@p0, 'LFP-60V30Ah', @p1, 60.0, @p2, @p3, @p4, @p5, @p6, @p7, @p8, @p9, @p10, @p11, @p11, @p12)
                    """,
                    b.Uid, AppSettings.DefaultBatteryCapacityWh, b.Soc, b.Soh, b.V, b.A, b.T, b.Dv, b.Cyc, b.Bms, b.Holder, b.HolderUser, now);
                batIds[b.Uid] = id;
                if (b.HolderUser.HasValue)
                {
                    Execute(
                        """
                        INSERT INTO battery_history (battery_id, battery_uid, user_id, action, soc, soh, temp_c, cell_delta_mv, bms_status, note, created_at)
                        VALUES (@p0, @p1, @p2, 'REGISTERED', @p3, @p4, @p5, @p6, @p7, 'Đăng ký pin ban đầu theo tài khoản xe', @p8)
                        """,
                        id, b.Uid, b.HolderUser.Value, b.Soc, b.Soh, b.T, b.Dv, b.Bms, now);
                }
            }

            var hustSlots = new Dictionary<int, (string Status, long ChargerOn, double Temp, string? BatUid)>
            {
                [1] = ("READY", 0, 29.0, "BAT-LFP-001"),
                [2] = ("READY", 0, 29.4, "BAT-LFP-002"),
                [3] = ("READY", 0, 30.1, "BAT-LFP-003"),
                [4] = ("CHARGING", 1, 34.2, "BAT-LFP-004"),
                [5] = ("EMPTY", 0, 27.5, null),
                [6] = ("CHARGING", 1, 35.0, "BAT-LFP-005"),
            };
            var cgSlots = new Dictionary<int, (string Status, long ChargerOn, double Temp, string? BatUid)>
            {
                [1] = ("READY", 0, 28.4, "BAT-LFP-006"),
                [2] = ("READY", 0, 29.1, "BAT-LFP-007"),
                [3] = ("CHARGING", 1, 33.8, "BAT-LFP-008"),
                [4] = ("CHARGING", 1, 34.6, "BAT-LFP-009"),
                [5] = ("EMPTY", 0, 27.2, null),
                [6] = ("EMPTY", 0, 27.0, null),
            };

            foreach (var (stnId, layout) in new[] { (stn1Id, hustSlots), (stn2Id, cgSlots) })
            {
                for (var num = 1; num <= 6; num++)
                {
                    var s = layout[num];
                    long? batId = s.BatUid is not null ? batIds[s.BatUid] : null;
                    Execute(
                        """
                        INSERT INTO slots (
                            station_id, slot_number, status, lock_engaged, door_closed,
                            charger_on, slot_temp_c, battery_id, updated_at
                        ) VALUES (@p0, @p1, @p2, 1, 1, @p3, @p4, @p5, @p6)
                        """,
                        stnId, num, s.Status, s.ChargerOn, s.Temp, batId, now);
                }
            }

            Execute(
                """
                INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                VALUES ('TX-SEED-001', @p0, NULL, 'BONUS', 'BONUS', 250000, 250000, 'INIT_BONUS', 'Tiền thưởng khởi tạo tài khoản SmartSwapEV', @p1)
                """, rider01Id, now);

            Execute(
                """
                INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                VALUES ('TX-SEED-002', @p0, NULL, 'BONUS', 'BONUS', 120000, 120000, 'INIT_BONUS', 'Tiền thưởng khởi tạo tài khoản SmartSwapEV', @p1)
                """, rider02Id, now);

            Execute(
                """
                INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
                VALUES (NULL, 'SYSTEM', 'SEED_DATABASE', 'SYSTEM', 'INIT', '{"stations":2,"slots":12,"batteries":12}', @p0)
                """, now);
        });
    }

    public void Dispose()
    {
        lock (SyncRoot)
        {
            _conn.Close();
            _conn.Dispose();
        }
        SqliteConnection.ClearAllPools();
    }
}
