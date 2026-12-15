"""Local DISTILLER PRO API."""
import ipaddress
import re
import aiohttp

PRIVATE_NETWORKS = tuple(
    ipaddress.IPv4Network(cidr)
    for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)
BINARY_FIELDS = ("alarm", "warning", "fault", "battery_low", "battery_critical")


class InvalidAuth(Exception):
    """Controller rejected the API key."""

def validate_host(value: str) -> str:
    addr = ipaddress.IPv4Address(value.strip())
    if not any(addr in network for network in PRIVATE_NETWORKS):
        raise ValueError("Use the controller's private IPv4 address")
    return str(addr)

async def fetch_state(session, host, key):
    host = validate_host(host)
    if not re.fullmatch(r"[a-f0-9]{32}", key):
        raise InvalidAuth
    async with session.get(
        f"http://{host}/api/ha/local/state",
        headers={"X-Thermo-Key": key},
        timeout=aiohttp.ClientTimeout(total=5),
        allow_redirects=False,
    ) as response:
        if response.status == 403:
            raise InvalidAuth
        response.raise_for_status()
        if response.status != 200:
            raise ValueError("Unexpected HTTP response")
        data = await response.json()
    return validate_state(data)


def validate_state(data):
    """Check the controller response before publishing readings."""
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data.get("schema") != 1:
        raise ValueError("Unsupported API schema")
    if not isinstance(data.get("id"), str) or not re.fullmatch(r"[0-9a-f]{12}", data["id"]):
        raise ValueError("Invalid device ID")
    state = data.get("state")
    firmware = state.get("firmware") if isinstance(state, dict) else None
    if not isinstance(firmware, str) or not firmware.strip():
        raise ValueError("Invalid controller state")
    for field in BINARY_FIELDS:
        value = state.get(field)
        if value is not None and (type(value) is not int or value not in (0, 1)):
            # Keep unrelated readings available, mark this sensor unknown.
            state[field] = None
    return data
