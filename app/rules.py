"""Threshold rules. Edit THRESHOLDS to tune fault detection."""
# sensor: (unit, warning_high, critical_high)
THRESHOLDS = {
    "temperature": ("C", 80.0, 95.0),
    "vibration": ("mm/s", 5.0, 8.0),
    "pressure": ("bar", 7.0, 9.0),
}


def evaluate(reading: dict) -> dict:
    """Return {sensor: 'normal' | 'warning' | 'critical'} for one reading."""
    result = {}
    for sensor, (_unit, warn, crit) in THRESHOLDS.items():
        value = reading[sensor]
        if value >= crit:
            result[sensor] = "critical"
        elif value >= warn:
            result[sensor] = "warning"
        else:
            result[sensor] = "normal"
    return result


def machine_status(levels: dict) -> str:
    values = set(levels.values())
    if "critical" in values:
        return "fault"
    if "warning" in values:
        return "warning"
    return "normal"
