from __future__ import annotations


class SqlExpr:
    def __init__(self, sql: str, is_constant: bool = True):
        self.sql = sql
        self.is_constant = is_constant

    def __str__(self) -> str:
        return self.sql


def from_hex(hex_string: str) -> SqlExpr:
    return SqlExpr(f"FROM_HEX('{hex_string}')", is_constant=False)


def _col_ref(table_alias: str, column_name: str) -> str:
    return f"{table_alias}.`{column_name}`"


def _compile_value(value) -> str:
    if isinstance(value, SqlExpr):
        return str(value)
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return str(value)


def _chunked(items: list, chunk_size: int) -> list[list]:
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


class FilterField:
    def __init__(self, expr, left=None, right=None):
        self.expr = expr
        self.left = left
        self.right = right

    @staticmethod
    def custom(raw_sql: str) -> "FilterField":
        return FilterField(None, left=raw_sql)

    @staticmethod
    def equals(column_name: str, value) -> "FilterField":
        return FilterField("=", left=column_name, right=value)

    @staticmethod
    def isin(column_name: str, values: list) -> "FilterField":
        return FilterField("IN", left=column_name, right=values)

    def compile(self, table_alias: str, client_name: str | None = None) -> str:
        if self.expr is None:
            return str(self.left)

        if self.expr == "=":
            return f"{_col_ref(table_alias, self.left)} = {_compile_value(self.right)}"

        if self.expr == "IN":
            values = list(self.right or [])
            non_constant = any(
                isinstance(v, SqlExpr) and not v.is_constant for v in values
            )

            col_sql = _col_ref(table_alias, self.left)

            if client_name == "snowflake" and non_constant and len(values) > 50:
                # Snowflake rejects IN-lists with >50 non-constant values (e.g. FROM_HEX(...)).
                parts = []
                for chunk in _chunked(values, 50):
                    compiled = ", ".join(_compile_value(v) for v in chunk)
                    parts.append(f"{col_sql} IN ({compiled})")
                return "(" + " OR ".join(parts) + ")"

            compiled = ", ".join(_compile_value(v) for v in values)
            return f"{col_sql} IN ({compiled})"

        raise ValueError(f"Unknown filter expr: {self.expr}")