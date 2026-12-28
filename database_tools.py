import json
import sqlite3
from pathlib import Path


class DatabaseTools:
    """Provide database operations using one shared SQLite connection."""

    def __init__(self, db_path: str):
        # Open the database in read-only mode.
        database_uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
        self.connection = sqlite3.connect(database_uri, uri=True)

    def describe_table(self, table_name: str) -> str:
        cursor = self.connection.cursor()

        try:
            # Quote the table name safely because SQL parameters cannot
            # be used for table or column identifiers.
            quoted_table = '"' + table_name.replace('"', '""') + '"'

            cursor.execute(f"PRAGMA table_info({quoted_table})")
            columns = cursor.fetchall()

            if not columns:
                return json.dumps({
                    "error": f"Table '{table_name}' does not exist."
                })

            column_info = [
                {
                    "name": column[1],
                    "type": column[2]
                }
                for column in columns
            ]

            cursor.execute(f"SELECT * FROM {quoted_table} LIMIT 5")
            rows = cursor.fetchall()

            if not rows:
                return json.dumps({
                    "error": f"Table '{table_name}' exists but contains no records."
                })

            column_names = [column[0] for column in cursor.description]
            sample_rows = [
                dict(zip(column_names, row))
                for row in rows
            ]

            response = {
                "table_name": table_name,
                "columns": column_info,
                "sample_rows": sample_rows
            }
            return json.dumps(response, default=str)

        except sqlite3.Error as error:
            return json.dumps({"error": str(error)})

    def fetch_all_tables(self) -> str:
        """Return all user-defined table names as a JSON string."""
        cursor = self.connection.cursor()

        try:
            cursor.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            tables = [row[0] for row in cursor.fetchall()]
            return json.dumps(tables)
        except sqlite3.Error as error:
            return json.dumps({"error": str(error)})

    def execute_sql(self, query: str) -> str:
        cursor = self.connection.cursor()

        try:
            cursor.execute(query)

            column_names = [
                description[0]
                for description in cursor.description
            ] if cursor.description else []

            rows = cursor.fetchall()

            if not rows:
                return json.dumps({
                    "columns": column_names,
                    "rows": [],
                    "message": "Query executed successfully but returned no rows."
                })

            total_rows = len(rows)
            result_rows = rows[:100]

            response = {
                "columns": column_names,
                "rows": result_rows,
                "message": f"Showing {len(result_rows)} results out of {total_rows}"
            }
            return json.dumps(response, default=str)

        except sqlite3.Error as error:
            return json.dumps({"error": str(error)})

    def close(self) -> None:
        """Close the shared database connection."""
        self.connection.close()
