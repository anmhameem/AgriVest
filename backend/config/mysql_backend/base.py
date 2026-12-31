"""MySQL backend preserving the original SQL identifier `Progress_%`.

mysqlclient uses percent formatting when DB-API parameters are supplied.
Escape the one legacy identifier at that boundary, never parameter values.
All other behavior is inherited from Django's MySQL backend.
"""
from django.db.backends.mysql.base import CursorWrapper as MySQLCursorWrapper
from django.db.backends.mysql.base import DatabaseWrapper as MySQLDatabaseWrapper
from django.utils.asyncio import async_unsafe


def escape_progress_identifier(query):
    if isinstance(query, bytes):
        return query.replace(b'`Progress_%`', b'`Progress_%%`')
    return query.replace('`Progress_%`', '`Progress_%%`')


class CursorWrapper(MySQLCursorWrapper):
    def execute(self, query, args=None):
        if args is not None:
            query = escape_progress_identifier(query)
        return super().execute(query, args)

    def executemany(self, query, args):
        return super().executemany(escape_progress_identifier(query), args)


class DatabaseWrapper(MySQLDatabaseWrapper):
    @async_unsafe
    def create_cursor(self, name=None):
        return CursorWrapper(self.connection.cursor())
