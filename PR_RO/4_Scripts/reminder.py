#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PR System Reminder
"""

import csv
import json
import logging
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    import win32api
    import win32con
    import win32gui
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
CONFIG_FILE = SCRIPT_DIR / "settings.json"
DATA_DIR = PROJECT_ROOT / "1_Base_Data"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "app.log"

reminder_history = defaultdict(set)


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def configure_console_encoding():
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def first_present_value(row, keys):
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def parse_datetime(value, formats):
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def validate_meeting_row(row, index):
    date_str = first_present_value(row, ["التاريخ", "ط§ظ„طھط§ط±ظٹط®"])
    time_str = first_present_value(row, ["الوقت", "ط§ظ„ظˆظ‚طھ"])
    title = first_present_value(row, ["العنوان", "ط§ظ„ط¹ظ†ظˆط§ظ†"]) or f"row {index}"

    if not date_str or not time_str:
        logging.warning("Meetings row %s skipped: missing date/time.", title)
        return None

    meeting_dt = parse_datetime(
        f"{date_str} {time_str}",
        ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"],
    )
    if not meeting_dt:
        logging.warning("Meetings row %s skipped: invalid datetime '%s %s'.", title, date_str, time_str)
    return meeting_dt


def validate_task_row(row, index):
    due_str = first_present_value(row, ["تاريخ الاستحقاق", "طھط§ط±ظٹط® ط§ظ„ط§ط³طھط­ظ‚ط§ظ‚"])
    title = first_present_value(row, ["العنوان", "ط§ظ„ط¹ظ†ظˆط§ظ†"]) or f"row {index}"

    if not due_str:
        logging.warning("Tasks row %s skipped: missing due date.", title)
        return None

    due_dt = parse_datetime(
        due_str,
        ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"],
    )
    if not due_dt:
        logging.warning("Tasks row %s skipped: invalid due datetime '%s'.", title, due_str)
    return due_dt


def validate_request_row(row):
    date_str = first_present_value(row, ["التاريخ", "ط§ظ„طھط§ط±ظٹط®"])
    status = first_present_value(row, ["الحالة", "ط§ظ„ط­ط§ظ„ط©"])
    return date_str, status


def load_config():
    default_config = {
        "reminders": {
            "meetings": {"enabled": True, "before_minutes": [30, 60, 1440]},
            "tasks": {"enabled": True, "before_minutes": [60, 1440]},
            "requests": {"enabled": True},
        },
        "sound": {"enabled": True},
        "data_path": str(DATA_DIR),
        "check_interval": 300,
    }

    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not loaded.get("data_path"):
                loaded["data_path"] = str(DATA_DIR)
            return loaded
        except Exception as exc:
            logging.exception("Failed loading config, fallback to defaults: %s", exc)
            return default_config

    save_config(default_config)
    return default_config


def save_config(config):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_FILE.open("w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def read_csv_safe(filepath):
    data = []
    csv_path = Path(filepath)
    if not csv_path.exists():
        logging.warning("CSV file does not exist: %s", csv_path)
        return data

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    except Exception as e:
        logging.exception("Error reading CSV %s: %s", csv_path, e)

    return data


def show_windows_notification(title, message):
    if PLYER_AVAILABLE:
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="PR System",
                timeout=20,
            )
            return
        except Exception:
            pass

    if WIN32_AVAILABLE:
        try:
            _notify_win32(title, message)
            return
        except Exception:
            pass

    logging.info("NOTIFY: %s | %s", title, message)


def _notify_win32(title, message):
    hwnd = win32gui.GetForegroundWindow()
    win32api.MessageBox(hwnd, message, title, win32con.MB_OK | win32con.MB_ICONINFORMATION)


def check_meetings(config):
    if not config.get("reminders", {}).get("meetings", {}).get("enabled", True):
        return

    meetings_file = Path(config["data_path"]) / "Meetings.csv"
    meetings = read_csv_safe(meetings_file)

    now = datetime.now()
    reminder_key = "meetings_checked"

    for idx, meeting in enumerate(meetings, start=2):
        try:
            meeting_datetime = validate_meeting_row(meeting, idx)
            if not meeting_datetime:
                continue
            time_str = meeting_datetime.strftime("%H:%M:%S")

            if meeting_datetime < now:
                continue

            minutes_until = (meeting_datetime - now).total_seconds() / 60
            before_options = config.get("reminders", {}).get("meetings", {}).get("before_minutes", [30, 60, 1440])

            for remind_min in before_options:
                if 0 < minutes_until <= remind_min:
                    meeting_id = first_present_value(meeting, ["رقم الاجتماع", "ط±ظ‚ظ… ط§ظ„ط§ط¬طھظ…ط§ط¹"]) or str(idx)
                    key = f"meeting_{meeting_id}_{remind_min}"
                    if key not in reminder_history[reminder_key]:
                        reminder_history[reminder_key].add(key)
                        title = first_present_value(meeting, ["العنوان", "ط§ظ„ط¹ظ†ظˆط§ظ†"]) or "اجتماع"
                        location = first_present_value(meeting, ["المكان", "ط§ظ„ظ…ظƒط§ظ†"]) or "-"
                        attendees = first_present_value(meeting, ["الحضور", "ط§ظ„ط­ط¶ظˆط±"]) or "-"
                        show_windows_notification(
                            "Meeting Reminder",
                            f"{title}\nTime: {time_str}\nLocation: {location}\nAttendees: {attendees}",
                        )
                    break
        except Exception as e:
            logging.exception("Failed processing Meetings row %s: %s", idx, e)


def check_tasks(config):
    if not config.get("reminders", {}).get("tasks", {}).get("enabled", True):
        return

    tasks_file = Path(config["data_path"]) / "Tasks.csv"
    tasks = read_csv_safe(tasks_file)

    now = datetime.now()
    reminder_key = "tasks_checked"

    for idx, task in enumerate(tasks, start=2):
        try:
            due_datetime = validate_task_row(task, idx)
            if not due_datetime:
                continue
            due_date_str = due_datetime.strftime("%Y-%m-%d %H:%M:%S")

            if due_datetime < now:
                continue

            minutes_until = (due_datetime - now).total_seconds() / 60
            before_options = config.get("reminders", {}).get("tasks", {}).get("before_minutes", [60, 1440])

            for remind_min in before_options:
                if 0 < minutes_until <= remind_min:
                    task_id = first_present_value(task, ["رقم المهمة", "ط±ظ‚ظ… ط§ظ„ظ…ظ‡ظ…ط©"]) or str(idx)
                    key = f"task_{task_id}_{remind_min}"
                    if key not in reminder_history[reminder_key]:
                        reminder_history[reminder_key].add(key)
                        priority = first_present_value(task, ["الأولوية", "ط§ظ„ط£ظˆظ„ظˆظٹط©"]) or "-"
                        title = first_present_value(task, ["العنوان", "ط§ظ„ط¹ظ†ظˆط§ظ†"]) or "مهمة"
                        show_windows_notification(
                            "Task Reminder",
                            f"{title}\nDue: {due_date_str}\nPriority: {priority}",
                        )
                    break
        except Exception as e:
            logging.exception("Failed processing Tasks row %s: %s", idx, e)


def check_new_requests(config):
    if not config.get("reminders", {}).get("requests", {}).get("enabled", True):
        return

    requests_file = Path(config["data_path"]) / "Requests.csv"
    requests = read_csv_safe(requests_file)

    today = datetime.now().strftime("%Y-%m-%d")
    reminder_key = "new_requests_checked"

    new_count = 0
    for req in requests:
        date_str, status = validate_request_row(req)
        if date_str == today and status in ("جديد", "ط¬ط¯ظٹط¯"):
            new_count += 1

    if new_count > 0:
        key = f"new_requests_{today}"
        if key not in reminder_history[reminder_key]:
            reminder_history[reminder_key].add(key)
            show_windows_notification("New Requests", f"You have {new_count} new request(s) today.")


def run_reminder_loop():
    logging.info("=" * 50)
    logging.info("PR System Reminder started")

    config = load_config()
    check_interval = config.get("check_interval", 300)

    logging.info("Data path: %s", config.get("data_path"))
    logging.info("Check interval: %ss", check_interval)
    logging.info("Press Ctrl+C to stop.")
    logging.info("=" * 50)

    while True:
        try:
            check_meetings(config)
            check_tasks(config)
            check_new_requests(config)
        except Exception as e:
            logging.exception("Main loop error: %s", e)

        time.sleep(check_interval)


def install_scheduler():
    script_path = Path(__file__).resolve()
    cmd = f'schtasks /create /tn "PR Reminder" /tr "pythonw {script_path}" /sc minute /mo 5 /f'
    result = subprocess.run(cmd, shell=True)
    if result.returncode == 0:
        logging.info("Task scheduler entry installed.")
    else:
        logging.error("Task scheduler install failed with code: %s", result.returncode)


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install":
            install_scheduler()
            return
        if sys.argv[1] == "--config":
            config = load_config()
            print(json.dumps(config, ensure_ascii=False, indent=2))
            return

    try:
        run_reminder_loop()
    except KeyboardInterrupt:
        logging.info("Reminder stopped by user.")


if __name__ == "__main__":
    configure_console_encoding()
    setup_logging()
    main()
