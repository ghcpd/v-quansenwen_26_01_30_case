import pytest

from data_validation.clients import Client
from data_validation.consts import (
    CONFIG_FILTER_SOURCE_COLUMN,
    CONFIG_FILTER_SOURCE_VALUE,
    CONFIG_FILTER_TARGET_COLUMN,
    CONFIG_FILTER_TARGET_VALUE,
    CONFIG_TYPE,
    FILTER_TYPE_EQUALS,
    FILTER_TYPE_ISIN,
)
from data_validation.query_builder.query_builder import from_hex
from data_validation.validation_builder import ConfigManager, ValidationBuilder


def test_snowflake_splits_large_non_constant_in_lists():
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [from_hex(f"{i:064x}") for i in range(51)]

    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "BINARY_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "BINARY_ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t7")

    parts = sql.replace("WHERE ", "").split(" OR ")
    assert len(parts) == 2
    assert all(p.count("FROM_HEX(") <= 50 for p in parts)
    assert all(" IN (" in p for p in parts)


def test_snowflake_constant_values_over_50_do_not_split():
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [f"val_{i}" for i in range(60)]

    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t0")
    assert " OR " not in sql
    assert sql.count("val_") == 60


def test_non_snowflake_non_constant_over_50_no_split_or_error():
    source = Client(name="bigquery")
    target = Client(name="bigquery")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [from_hex(f"{i:064x}") for i in range(60)]
    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "BINARY_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "BINARY_ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t1")
    assert sql.count("FROM_HEX(") == 60
    assert " OR " not in sql


def test_snowflake_non_constant_boundary_at_50_not_split():
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [from_hex(f"{i:064x}") for i in range(50)]
    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "BINARY_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "BINARY_ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t2")
    assert sql.count("FROM_HEX(") == 50
    assert " OR " not in sql


def test_snowflake_split_clause_parenthesized_with_and():
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [from_hex(f"{i:064x}") for i in range(55)]
    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "BINARY_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "BINARY_ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )
    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_EQUALS,
            CONFIG_FILTER_SOURCE_COLUMN: "OTHER_COL",
            CONFIG_FILTER_SOURCE_VALUE: "abc",
            CONFIG_FILTER_TARGET_COLUMN: "OTHER_COL",
            CONFIG_FILTER_TARGET_VALUE: "abc",
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t3")
    assert sql.startswith("WHERE (")
    assert " OR " in sql
    assert sql.count(" OR ") == 1
    assert ") AND " in sql