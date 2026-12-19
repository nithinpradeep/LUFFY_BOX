
import json
import os
import re
import subprocess
from typing import Any
import shutil

SMARTCTL_PATH = "/usr/sbin/smartctl"

DEFAULT_SMART_DEVICE = (
    "/dev/disk/by-id/"
    "ata-ST1000VX005-2EZ102_W9C21EQM"
)


def _run_command(command: list[str]) -> dict[str, Any]:
    """Run a read-only system command and return parsed JSON."""
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    return json.loads(result.stdout)


def _to_gb(size_bytes: int) -> float:
    return round(size_bytes / (1024 ** 3), 2)

def _get_filesystem_usage(mount_point: str | None) -> dict[str, Any]:
    """Return read-only filesystem usage for a mounted partition."""

    if not mount_point:
        return {
            "total_bytes": None,
            "used_bytes": None,
            "available_bytes": None,
            "usage_percent": None,
        }

    try:
        usage = shutil.disk_usage(mount_point)

        return {
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "available_bytes": usage.free,
            "usage_percent": round(
                (usage.used / usage.total) * 100, 2
            ) if usage.total else 0,
        }

    except OSError:
        return {
            "total_bytes": None,
            "used_bytes": None,
            "available_bytes": None,
            "usage_percent": None,
        }

def get_physical_disks() -> dict[str, Any]:
    """Discover PiBOX USB/SATA storage and filesystem usage."""

    data = _run_command([
        "lsblk",
        "--json",
        "--bytes",
        "-o",
        "NAME,PATH,MODEL,SERIAL,SIZE,TYPE,FSTYPE,MOUNTPOINT,PKNAME",
    ])

    disks = []
    filesystem_totals = {
        "total_bytes": 0,
        "used_bytes": 0,
        "available_bytes": 0,
    }

    # Avoid counting the same filesystem more than once.
    counted_filesystems = set()

    for device in data.get("blockdevices", []):
        if device.get("type") != "disk":
            continue

        device_name = device.get("name", "")

        if not device_name.startswith("sd"):
            continue

        model = (device.get("model") or "").strip()
        serial = (device.get("serial") or "").strip()

        # Identify the configured PiBOX HDD.
        if model != "ST1000VX005-2EZ102" or serial != "W9C21EQM":
            continue

        partitions = []

        for partition in device.get("children") or []:
            mount_point = partition.get("mountpoint")

            usage = _get_filesystem_usage(mount_point)

            partitions.append({
                "name": partition.get("name"),
                "device": partition.get("path"),
                "size_bytes": partition.get("size"),
                "size_gb": _to_gb(partition.get("size") or 0),
                "filesystem": partition.get("fstype"),
                "mount_point": mount_point,
                "filesystem_usage": usage,
            })

            # Aggregate each mounted filesystem only once.
            if mount_point and usage["total_bytes"] is not None:
                try:
                    filesystem_id = os.stat(mount_point).st_dev

                    if filesystem_id not in counted_filesystems:
                        counted_filesystems.add(filesystem_id)

                        filesystem_totals["total_bytes"] += usage["total_bytes"]
                        filesystem_totals["used_bytes"] += usage["used_bytes"]
                        filesystem_totals["available_bytes"] += usage["available_bytes"]

                except OSError:
                    pass

        total = filesystem_totals["total_bytes"]
        used = filesystem_totals["used_bytes"]

        disks.append({
            "name": device.get("name"),
            "device": device.get("path"),
            "model": device.get("model"),
            "serial": device.get("serial"),
            "capacity_bytes": device.get("size"),
            "capacity_gb": _to_gb(device.get("size") or 0),
            "interface": "USB/SATA",
            "partitions": partitions,
            "partition_count": len(partitions),
        })

    total = filesystem_totals["total_bytes"]
    used = filesystem_totals["used_bytes"]

    filesystem_usage = {
        **filesystem_totals,
        "usage_percent": round((used / total) * 100, 2) if total else None,
        "total_gb": _to_gb(total) if total else None,
        "used_gb": _to_gb(used) if total else None,
        "available_gb": (
            _to_gb(filesystem_totals["available_bytes"]) if total else None
        ),
    }

    return {
        "data_source": "live_system",
        "disk_count": len(disks),
        "disks": disks,
        "filesystem_usage": filesystem_usage,
    }

def _extract_attribute(attributes: str, attribute_name: str) -> int | None:
    """Extract the raw integer value of a SMART attribute."""

    for line in attributes.splitlines():
        parts = line.split()

        if len(parts) < 10:
            continue

        if parts[1] == attribute_name:
            # SMART columns:
            # ID, ATTRIBUTE_NAME, FLAG, VALUE, WORST,
            # THRESH, TYPE, UPDATED, WHEN_FAILED, RAW_VALUE
            raw_value = parts[9]

            match = re.match(r"^(\d+)", raw_value)

            if match:
                return int(match.group(1))

    return None


def _extract_temperature(attributes: str) -> int | None:
    """Extract disk temperature from SMART attributes."""

    temperature = _extract_attribute(
        attributes, "Temperature_Celsius"
    )

    if temperature is None:
        temperature = _extract_attribute(
            attributes, "Airflow_Temperature_Cel"
        )

    return temperature


def _extract_self_tests(report: str) -> list[dict[str, Any]]:
    """Extract SMART self-test history."""

    tests = []

    for line in report.splitlines():
        match = re.match(
            r"^\s*#\s*(\d+)\s+(.+?)\s{2,}"
            r"(.+?)\s{2,}(\d+)%\s+(\d+)\s+(.+?)\s*$",
            line,
        )

        if not match:
            continue

        tests.append({
            "number": int(match.group(1)),
            "description": match.group(2).strip(),
            "status": match.group(3).strip(),
            "remaining_percent": int(match.group(4)),
            "lifetime_hours": int(match.group(5)),
            "first_error_lba": match.group(6).strip(),
        })

    return tests


def get_smart_report() -> dict[str, Any]:
    """Read SMART information from the configured PiBOX HDD."""

    device = os.getenv(
        "LUFFYBOX_SMART_DEVICE",
        DEFAULT_SMART_DEVICE,
    )

    result = subprocess.run(
        [
            "sudo",
            "-n",
            SMARTCTL_PATH,
            "-a",
            "-d",
            "sat",
            device,
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    report = result.stdout or ""
    if result.stderr:
        report += "\n" + result.stderr

    if not report.strip():
        raise RuntimeError("smartctl returned an empty response")

    model_match = re.search(
        r"^Device Model:\s*(.+)$", report, re.MULTILINE
    )
    serial_match = re.search(
        r"^Serial Number:\s*(.+)$", report, re.MULTILINE
    )
    firmware_match = re.search(
        r"^Firmware Version:\s*(.+)$", report, re.MULTILINE
    )
    capacity_match = re.search(
        r"^User Capacity:\s*([\d,]+) bytes", report, re.MULTILINE
    )
    health_match = re.search(
        r"^SMART overall-health self-assessment test result:\s*(.+)$",
        report,
        re.MULTILINE,
    )

    attributes_section = report.split(
        "SMART Attributes Data Structure revision number:"
    )[-1]

    error_match = re.search(
        r"SMART Error Log Version:.*?\n(.*?)(?:\nSMART Self-test log|\Z)",
        report,
        re.DOTALL,
    )

    tests = _extract_self_tests(report)

    latest_test = tests[0] if tests else None

    return {
        "data_source": "smartctl",
        "device": device,
        "model": model_match.group(1).strip() if model_match else None,
        "serial": serial_match.group(1).strip() if serial_match else None,
        "firmware": firmware_match.group(1).strip() if firmware_match else None,
        "capacity_bytes": (
            int(capacity_match.group(1).replace(",", ""))
            if capacity_match else None
        ),
        "smart_supported": "SMART support is: Available" in report,
        "smart_enabled": "SMART support is: Enabled" in report,
        "health_status": (
            health_match.group(1).strip()
            if health_match else "UNKNOWN"
        ),
        "temperature_celsius": _extract_temperature(attributes_section),
        "power_on_hours": _extract_attribute(
            attributes_section, "Power_On_Hours"
        ),
        "power_cycle_count": _extract_attribute(
            attributes_section, "Power_Cycle_Count"
        ),
        "attributes": {
            "reallocated_sectors": _extract_attribute(
                attributes_section, "Reallocated_Sector_Ct"
            ),
            "pending_sectors": _extract_attribute(
                attributes_section, "Current_Pending_Sector"
            ),
            "offline_uncorrectable": _extract_attribute(
                attributes_section, "Offline_Uncorrectable"
            ),
            "udma_crc_errors": _extract_attribute(
                attributes_section, "UDMA_CRC_Error_Count"
            ),
            "reported_uncorrectable": _extract_attribute(
                attributes_section, "Reported_Uncorrect"
            ),
            "command_timeouts": _extract_attribute(
                attributes_section, "Command_Timeout"
            ),
        },
        "error_log": (
            error_match.group(1).strip()
            if error_match else "Unavailable"
        ),
        "self_tests": tests,
        "latest_self_test": latest_test,
        "smartctl_exit_code": result.returncode,
    }
