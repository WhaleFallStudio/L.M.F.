extends Node

## Shared game data: levels, records and local accounts.
##
## All writable files live under user:// so the Godot build never tries
## to write into the res:// project folder.

signal records_changed
signal user_changed

const LEVEL_PATH := "res://assets/maps/part0/map0.txt"
const RECORDS_PATH := "user://records.json"
const ACCOUNTS_PATH := "user://accounts.json"
const LOG_DIR := "user://logs"

const FALLBACK_LEVEL := """
; name: Fallback
; par: 0
#########
#@  \\   #
#   $   #
#########
"""

var levels: Array = []
var warnings: Array = []
var records: Dictionary = {}
var accounts: Dictionary = {}
var current_user: String = ""
var selected_level: int = 0

var _username_regex := RegEx.new()


func _ready() -> void:
    _username_regex.compile("^[A-Za-z0-9_-]{3,20}$")
    DirAccess.make_dir_recursive_absolute(LOG_DIR)
    load_levels()
    load_records()
    load_accounts()
    if Settings.last_user != "" and accounts.has(Settings.last_user):
        current_user = Settings.last_user


func load_levels() -> void:
    var text := FileAccess.get_file_as_string(LEVEL_PATH)
    if text.is_empty():
        log_message("levels", "cannot read " + LEVEL_PATH)
        text = FALLBACK_LEVEL
    var report := LevelParser.parse(text, LEVEL_PATH)
    levels = report.get("levels", [])
    warnings = report.get("warnings", [])
    if levels.is_empty():
        var fallback := LevelParser.parse(FALLBACK_LEVEL, "<fallback>")
        levels = fallback.get("levels", [])
        warnings.append("using built-in fallback level")
    log_message(
        "levels",
        "loaded %d level(s), %d warning(s)"
        % [levels.size(), warnings.size()]
    )


func get_level(index: int) -> Dictionary:
    if levels.is_empty():
        return {}
    var safe := clampi(index, 0, levels.size() - 1)
    return levels[safe]


func level_count() -> int:
    return levels.size()


func first_incomplete_level() -> int:
    for index in range(levels.size()):
        var number := int(levels[index].get("number", index + 1))
        if not is_completed(number):
            return index
    return maxi(0, levels.size() - 1)


func is_completed(level_number: int) -> bool:
    var record := best_for(level_number)
    return int(record.get("completions", 0)) > 0


func best_for(level_number: int) -> Dictionary:
    var key := str(level_number)
    if records.has(key):
        var record = records[key]
        if record is Dictionary:
            return record
    return {}


# ---------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------

func load_records() -> void:
    var data: Variant = _load_json(RECORDS_PATH, {})
    if data is Dictionary:
        var stored = data.get("levels", {})
        if stored is Dictionary:
            records = stored
        else:
            records = {}
    else:
        records = {}


func save_records() -> void:
    _save_json(
        RECORDS_PATH,
        {"version": 2, "levels": records}
    )


func submit_record(
    level_number: int,
    seconds: float,
    moves: int
) -> Dictionary:
    var key := str(level_number)
    var record: Dictionary = {}
    if records.has(key) and records[key] is Dictionary:
        record = records[key].duplicate()
    var previous_time := float(record.get("best_time", 0.0))
    var previous_moves := int(record.get("best_moves", 0))
    record["best_time"] = previous_time
    record["best_moves"] = previous_moves
    record["attempts"] = int(record.get("attempts", 0)) + 1
    record["completions"] = int(record.get("completions", 0)) + 1
    record["last_played"] = Time.get_datetime_string_from_system()
    var new_best := false
    if previous_time <= 0.0 or seconds < previous_time:
        record["best_time"] = maxf(0.1, seconds)
        new_best = true
    if previous_moves <= 0 or moves < previous_moves:
        record["best_moves"] = maxi(1, moves)
        new_best = true
    records[key] = record
    save_records()
    records_changed.emit()
    return {"record": record, "new_best": new_best}


# ---------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------

func load_accounts() -> void:
    var data: Variant = _load_json(ACCOUNTS_PATH, {})
    if data is Dictionary:
        var stored = data.get("users", {})
        if stored is Dictionary:
            accounts = stored
        else:
            accounts = {}
    else:
        accounts = {}


func save_accounts() -> void:
    _save_json(
        ACCOUNTS_PATH,
        {"version": 2, "users": accounts}
    )


func register(
    username: String,
    password: String,
    confirm: String
) -> Dictionary:
    username = username.strip_edges()
    if password != confirm:
        return _auth_error("Passwords do not match.")
    if not _valid_username(username):
        return _auth_error(
            "Username must be 3-20 letters, digits, '_' or '-'."
        )
    if not _valid_password(password):
        return _auth_error("Password must be 4-64 characters.")
    if accounts.has(username):
        return _auth_error("Username already exists.")
    var salt := Crypto.new().generate_random_bytes(16).hex_encode()
    accounts[username] = {
        "salt": salt,
        "hash": _hash_password(salt, password),
        "created": Time.get_datetime_string_from_system(),
        "last_seen": "",
        "legacy": false,
    }
    save_accounts()
    return {
        "ok": true,
        "message": "Registration successful.",
        "username": username,
    }


func login(username: String, password: String) -> Dictionary:
    username = username.strip_edges()
    if not accounts.has(username):
        return _auth_error("User not found.")
    if password.is_empty():
        return _auth_error("Please enter your password.")
    var record = accounts[username]
    if not (record is Dictionary):
        return _auth_error("Account record is damaged.")
    if bool(record.get("legacy", false)):
        if _sha256(password) != str(record.get("hash", "")):
            return _auth_error("Wrong password.")
        var upgraded_salt := (
            Crypto.new().generate_random_bytes(16).hex_encode()
        )
        record["salt"] = upgraded_salt
        record["hash"] = _hash_password(upgraded_salt, password)
        record["legacy"] = false
    else:
        var salt := str(record.get("salt", ""))
        if salt.is_empty():
            return _auth_error("Account record is damaged.")
        if _hash_password(salt, password) != str(record.get("hash", "")):
            return _auth_error("Wrong password.")
    record["last_seen"] = Time.get_datetime_string_from_system()
    accounts[username] = record
    save_accounts()
    current_user = username
    Settings.last_user = username
    Settings.save_settings()
    user_changed.emit()
    return {
        "ok": true,
        "message": "Welcome back, %s." % username,
        "username": username,
    }


func logout() -> void:
    current_user = ""
    Settings.last_user = ""
    Settings.save_settings()
    user_changed.emit()


func _valid_username(username: String) -> bool:
    return _username_regex.search(username) != null


func _valid_password(password: String) -> bool:
    return password.length() >= 4 and password.length() <= 64


func _auth_error(message: String) -> Dictionary:
    return {"ok": false, "message": message, "username": ""}


func _hash_password(salt: String, password: String) -> String:
    return _sha256(salt + password)


func _sha256(text: String) -> String:
    var context := HashingContext.new()
    context.start(HashingContext.HASH_SHA256)
    context.update(text.to_utf8_buffer())
    return context.finish().hex_encode()


# ---------------------------------------------------------------------
# JSON and logs
# ---------------------------------------------------------------------

func _load_json(path: String, fallback: Variant) -> Variant:
    if not FileAccess.file_exists(path):
        return fallback
    var text := FileAccess.get_file_as_string(path)
    if text.is_empty():
        return fallback
    var parsed: Variant = JSON.parse_string(text)
    if parsed == null:
        log_message("json", "cannot parse " + path)
        return fallback
    return parsed


func _save_json(path: String, data: Variant) -> void:
    var file := FileAccess.open(path, FileAccess.WRITE)
    if file == null:
        log_message("json", "cannot write " + path)
        return
    file.store_string(JSON.stringify(data, "\t"))
    file.close()


func log_message(subject: String, message: String) -> void:
    var date := Time.get_date_string_from_system()
    var path := "%s/%s.txt" % [LOG_DIR, date]
    var file := FileAccess.open(path, FileAccess.READ_WRITE)
    if file == null:
        file = FileAccess.open(path, FileAccess.WRITE)
    if file == null:
        return
    file.seek_end()
    file.store_line(
        "[%s][%s] %s"
        % [Time.get_time_string_from_system(), subject, message]
    )
    file.close()
