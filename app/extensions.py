
from contextlib import contextmanager

import libsql_client

from flask import current_app


# ==================================================
# MAISON MUSE - TURSO DATABASE CONNECTION
# ==================================================


class DatabaseError(RuntimeError):
    """Application-level database exception."""
    pass


# ==================================================
# DATABASE CONNECTION
# ==================================================


def get_db():
    """
    Create a synchronous connection to the Turso database.

    Database credentials are retrieved from Flask
    configuration, which loads them from the .env file.

    The caller is responsible for closing the client.
    """

    database_url = current_app.config.get(
        "TURSO_DATABASE_URL"
    )

    auth_token = current_app.config.get(
        "TURSO_AUTH_TOKEN"
    )

    if not database_url or not auth_token:
        raise DatabaseError(
            "Turso database configuration is missing."
        )

    try:
        client = libsql_client.create_client_sync(
            url=database_url,
            auth_token=auth_token
        )

        return client

    except Exception as exc:

        current_app.logger.error(
            "Unable to initialize Turso database client."
        )

        raise DatabaseError(
            "Unable to connect to the database."
        ) from exc


# ==================================================
# CONNECTION LIFECYCLE MANAGEMENT
# ==================================================


@contextmanager
def db_connection():
    """
    Provide a database client and automatically close
    it after the operation is completed.
    """

    client = get_db()

    try:
        yield client

    finally:
        client.close()


# ==================================================
# INTERNAL SQL EXECUTION
# ==================================================


def _execute(sql, params=None):
    """
    Execute a parameterized SQL statement.

    This internal helper is used by all public
    database query functions.
    """

    if params is None:
        params = []

    try:

        with db_connection() as client:

            result = client.execute(
                sql,
                params
            )

            return result

    except DatabaseError:
        raise

    except Exception as exc:

        current_app.logger.error(
            "Database query execution failed. Error type: %s",
            type(exc).__name__
        )

        raise DatabaseError(
            "Database operation failed."
        ) from exc


# ==================================================
# FETCH MULTIPLE RECORDS
# ==================================================


def fetch_all(sql, params=None):
    """
    Execute a SELECT query and return all records
    as a list of dictionaries.
    """

    result = _execute(sql, params)

    columns = result.columns

    return [
        dict(zip(columns, row))
        for row in result.rows
    ]


# ==================================================
# FETCH SINGLE RECORD
# ==================================================


def fetch_one(sql, params=None):
    """
    Execute a SELECT query and return the first record
    as a dictionary.

    Returns None when no matching record exists.
    """

    result = _execute(sql, params)

    if not result.rows:
        return None

    return dict(
        zip(result.columns, result.rows[0])
    )


# ==================================================
# FETCH SINGLE VALUE
# ==================================================


def fetch_scalar(sql, params=None):
    """
    Return the first column of the first record.

    Useful for COUNT, SUM, MAX and MIN queries.
    """

    result = _execute(sql, params)

    if not result.rows:
        return None

    return result.rows[0][0]


# ==================================================
# INSERT / UPDATE / DELETE
# ==================================================


def execute_query(sql, params=None):
    """
    Execute an INSERT, UPDATE or DELETE statement.

    Returns the number of affected rows and
    the last inserted row ID, when available.
    """

    result = _execute(sql, params)

    return {
        "rows_affected": result.rows_affected,
        "last_insert_rowid": result.last_insert_rowid
    }


# ==================================================
# BATCH EXECUTION
# ==================================================


def execute_batch(statements):
    """
    Execute multiple SQL statements using the
    Turso client's transactional batch operation.

    Each statement must contain:
        (sql, params)
    """

    if not statements:
        return []

    try:

        with db_connection() as client:

            batch = [
                libsql_client.Statement(
                    sql,
                    params if params is not None else []
                )
                for sql, params in statements
            ]

            results = client.batch(batch)

            return [
                {
                    "rows_affected": result.rows_affected,
                    "last_insert_rowid": result.last_insert_rowid
                }
                for result in results
            ]

    except DatabaseError:
        raise

    except Exception as exc:

        current_app.logger.error(
            "Database batch execution failed. Error type: %s",
            type(exc).__name__
        )

        raise DatabaseError(
            "Database batch operation failed."
        ) from exc


# ==================================================
# DATABASE CONNECTION HEALTH CHECK
# ==================================================


def check_db_connection():
    """
    Verify whether the Turso database is accessible.

    Returns True when the test query succeeds.
    """

    try:

        result = fetch_scalar("SELECT 1")

        return result == 1

    except DatabaseError:

        return False


# ==================================================
# DATABASE INFORMATION
# ==================================================


def get_db_info():
    """
    Retrieve basic database information for
    development and troubleshooting.

    Does not expose database credentials.
    """

    return {
        "connected": check_db_connection(),
        "database_type": "Turso / libSQL",
        "sqlite_version": fetch_scalar(
            "SELECT sqlite_version()"
        ),
        "foreign_keys_enabled": bool(
            fetch_scalar("PRAGMA foreign_keys")
        ),
        "total_categories": fetch_scalar(
            "SELECT COUNT(*) FROM categories"
        ),
        "total_collections": fetch_scalar(
            "SELECT COUNT(*) FROM collections"
        ),
        "total_products": fetch_scalar(
            "SELECT COUNT(*) FROM products"
        ),
        "total_product_images": fetch_scalar(
            "SELECT COUNT(*) FROM product_images"
        )
    }
