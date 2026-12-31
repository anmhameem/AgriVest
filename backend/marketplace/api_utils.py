"""Shared JSON validation for the AgriVest feature endpoints."""
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.core.exceptions import ValidationError
from django.http import JsonResponse

from marketplace.auth_api import failure, parse_json


class ApiError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def endpoint(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except ApiError as exc:
            return failure(exc.message, exc.status)
        except ValidationError as exc:
            return failure(exc.messages[0], 400)
    return wrapped


def body(request):
    return parse_json(request)


def text(data, name, max_length, required=True):
    value = data.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, str) or (required and not value.strip()) or len(value.strip()) > max_length:
        raise ApiError(f'{name}: enter text of at most {max_length} characters.')
    return value.strip() or None


def integer(data, name, minimum=1, maximum=4294967295):
    value = data.get(name)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ApiError(f'{name}: enter an integer between {minimum} and {maximum}.')
    return value


def decimal(data, name, places=2, digits=15, minimum=Decimal('0'), positive=False):
    value = data.get(name)
    if isinstance(value, bool) or value is None:
        raise ApiError(f'{name}: enter a number.')
    try:
        result = Decimal(str(value))
        if not result.is_finite() or result < minimum or (positive and result <= 0):
            raise InvalidOperation
        quantized = result.quantize(Decimal(1).scaleb(-places))
        if result != quantized or result >= Decimal(10) ** (digits-places):
            raise InvalidOperation
    except (InvalidOperation, ValueError, OverflowError):
        raise ApiError(f'{name}: enter a valid number with at most {places} decimal places.')
    return quantized


def day(data, name):
    value = data.get(name)
    try:
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError
        return date.fromisoformat(value)
    except ValueError:
        raise ApiError(f'{name}: enter a date in YYYY-MM-DD format.')


def json(data, status=200):
    return JsonResponse(data, status=status)
