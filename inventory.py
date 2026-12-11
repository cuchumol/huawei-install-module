import ipaddress
from pathlib import Path
import yaml
from models import Device


def load_devices(path: Path) -> list[Device]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict) or "devices" not in data:
        raise ValueError(f"{path}: expected top-level key 'devices'")

    devices = []
    seen = set()

    for i, item in enumerate(data["devices"], start=1):
        try:
            hostname = str(item["hostname"]).strip()
            ip = str(ipaddress.ip_interface(str(item["ip"]).strip()).ip)
        except KeyError as e:
            raise ValueError(f"{path}: entry #{i} is missing {e}") from None
        except ValueError as e:
            raise ValueError(f"{path}: entry #{i}: {e}") from None

        if hostname in seen:
            raise ValueError(f"{path}: duplicate hostname {hostname}")
        seen.add(hostname)
        devices.append(Device(hostname, ip))

    return devices