
import json
import subprocess
from typing import Any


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


def get_physical_disks() -> dict[str, Any]:
    """Discover physical disks and their partitions using lsblk."""

    data = _run_command([
        "lsblk",
        "--json",
        "--bytes",
        "-o",
        "NAME,PATH,MODEL,SERIAL,SIZE,TYPE,FSTYPE,MOUNTPOINT,PKNAME",
    ])

    disks = []

    for device in data.get("blockdevices", []):
        # Only include SATA HDDs exposed through USB storage bridges.
        if device.get("type") != "disk":
            continue

        device_name = device.get("name", "")

        # Exclude internal NVMe and other non-SATA device types.
        if not device_name.startswith("sd"):
            continue

        # Exclude USB flash drives and other devices:
        # require a USB/SATA bridge model identifier for this initial setup.
        model = (device.get("model") or "").upper()

        if not model.startswith("RTL"):
            continue

        partitions = []

        for partition in device.get("children") or []:
            partitions.append({
                "name": partition.get("name"),
                "device": partition.get("path"),
                "size_bytes": partition.get("size"),
                "size_gb": _to_gb(partition.get("size") or 0),
                "filesystem": partition.get("fstype"),
                "mount_point": partition.get("mountpoint"),
            })

        disks.append({
            "name": device.get("name"),
            "device": device.get("path"),
            "model": device.get("model"),
            "serial": device.get("serial"),
            "capacity_bytes": device.get("size"),
            "capacity_gb": _to_gb(device.get("size") or 0),
            "interface": (
                "NVMe" if device.get("name", "").startswith("nvme")
                else "USB/SATA" if device.get("name", "").startswith("sd")
                else "Other"
            ),
            "partitions": partitions,
            "partition_count": len(partitions),
        })

    return {
        "data_source": "live_system",
        "disk_count": len(disks),
        "disks": disks,
    }
