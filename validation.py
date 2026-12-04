
import re
import math
from datetime import date


def validate_vin(vin):
    vin = str(vin).strip().upper()

    if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin):
        raise ValueError(
            "VIN must contain 17 valid characters."
        )

    return vin


def validate_mileage(mileage):
    value = float(mileage)

    if not math.isfinite(value):
        raise ValueError("Mileage must be finite.")

    if value < 0 or not value.is_integer():
        raise ValueError(
            "Mileage must be a nonnegative integer."
        )

    return int(value)


def validate_cost(cost):
    cost = float(cost)

    if not math.isfinite(cost) or cost < 0:
        raise ValueError(
            "Cost must be finite and nonnegative."
        )

    return round(cost, 2)


def validate_date(value):
    if isinstance(value, str):
        value = date.fromisoformat(value)

    if not isinstance(value, date):
        raise ValueError("Invalid date.")

    if value > date.today():
        raise ValueError(
            "Date cannot be in the future."
        )

    return value


def validate_severity(severity):
    if severity not in [
        "Minor", "Moderate", "Severe"
    ]:
        raise ValueError("Invalid failure severity.")

    return severity


def validate_diagnostic(document):
    if not isinstance(document, dict):
        raise ValueError(
            "Diagnostic data must be a JSON object."
        )

    code = document.get("dtc_code", "")

    if not isinstance(code, str):
        raise ValueError("Invalid diagnostic code.")

    code = code.strip().upper()

    if not re.fullmatch(
        r"[PBCU][0-3][0-9A-F]{3}", code
    ):
        raise ValueError(
            "Invalid diagnostic trouble code."
        )

    return {**document, "dtc_code": code}


def validate_service_type(service_type):
    service_type = str(service_type).strip()

    if not service_type:
        raise ValueError(
            "Service type cannot be empty."
        )

    return service_type
