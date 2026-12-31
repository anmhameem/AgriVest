"""Direct parameterized SQL helpers. No model/queryset operations are used here."""
from django.db import connection


def rows(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        cols = [col[0].lower() for col in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]


def one(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        row = cursor.fetchone()
        return None if row is None else dict(zip([c[0].lower() for c in cursor.description], row))


def execute(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def insert(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid
