"""Read-only measurements."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from . import DOMAIN
from .entity import DistillerEntity
from .names import entity_label
PARALLEL_UPDATES = 0

# Keep all entities enabled, including those used in existing automations.
DIAGNOSTIC_KEYS = {
    "rssi", "heap", "pause", "uptime",
    "rate1", "rate2", "rate3", "sensor1", "sensor2", "sensor3",
    "ready", "mode", "voltage", "battery_trend", "power_state",
    "wifi_reconnects", "reset_reason", "firmware", "telegram_mode",
}

# Leave temperature and battery icons to Home Assistant (dynamic by state).
ICONS = {
    "rssi": "mdi:wifi",
    "heap": "mdi:memory",
    "pause": "mdi:timer-alert-outline",
    "uptime": "mdi:clock-outline",
    "rate1": "mdi:chart-line",
    "rate2": "mdi:chart-line",
    "rate3": "mdi:chart-line",
    "sensor1": "mdi:thermometer-check",
    "sensor2": "mdi:thermometer-check",
    "sensor3": "mdi:thermometer-check",
    "ready": "mdi:list-status",
    "mode": "mdi:numeric",
    "voltage": "mdi:flash",
    "process_seconds": "mdi:timer-outline",
    "mode_text": "mdi:tune-variant",
    "battery_trend": "mdi:chart-line",
    "power_state": "mdi:power-plug",
    "wifi_reconnects": "mdi:wifi-sync",
    "reset_reason": "mdi:restart",
    "firmware": "mdi:chip",
    "telegram_mode": "mdi:message-outline",
}

DESCRIPTIONS = [
    ("t1", "Канал 1", "°C", "temperature", "measurement"),
    ("t2", "Канал 2", "°C", "temperature", "measurement"),
    ("t3", "Канал 3", "°C", "temperature", "measurement"),
    ("battery", "Заряд", "%", "battery", "measurement"),
    ("rssi", "Wi-Fi", "dBm", "signal_strength", "measurement"),
    ("heap", "Свободная память", "B", "data_size", "measurement"),
    ("pause", "Максимальная пауза цикла", "ms", "duration", None),
    ("uptime", "Время работы", "s", "duration", None),
    ("rate1", "Тренд 1", "°C/min", None, "measurement"),
    ("rate2", "Тренд 2", "°C/min", None, "measurement"),
    ("rate3", "Тренд 3", "°C/min", None, "measurement"),
    ("sensor1", "Состояние датчика 1", None, None, None),
    ("sensor2", "Состояние датчика 2", None, None, None),
    ("sensor3", "Состояние датчика 3", None, None, None),
    ("ready", "Готовность датчиков", None, None, None),
    ("mode", "Код режима", None, None, None),
    ("voltage", "Напряжение аккумулятора", "V", "voltage", "measurement"),
    ("process_seconds", "Длительность процесса", "s", "duration", None),
    ("mode_text", "Текущий режим", None, None, None),
    ("battery_trend", "Тренд напряжения", None, None, None),
    ("power_state", "Состояние питания", None, None, None),
    ("wifi_reconnects", "Переподключения Wi-Fi", None, None, "total_increasing"),
    ("reset_reason", "Причина перезагрузки (код)", None, None, None),
    ("firmware", "Версия прошивки", None, None, None),
    ("telegram_mode", "Режим Telegram", None, None, None),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DistillerSensor(coordinator, entry, *item) for item in DESCRIPTIONS])

class DistillerSensor(DistillerEntity, SensorEntity):
    def __init__(self, coordinator, entry, key, name, unit, device_class, state_class):
        name = entity_label(coordinator.data, key, name)
        super().__init__(coordinator, entry, key, name)
        if key in DIAGNOSTIC_KEYS:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if key in ICONS:
            self._attr_icon = ICONS[key]
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_state_class = state_class

    @property
    def native_value(self):
        return self.value
