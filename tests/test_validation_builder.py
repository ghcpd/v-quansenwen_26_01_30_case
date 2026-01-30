import pytest

from data_validation.clients import Client
from data_validation.consts import (
    CONFIG_FILTER_SOURCE_COLUMN,
    CONFIG_FILTER_SOURCE_VALUE,
    CONFIG_FILTER_TARGET_COLUMN,
    CONFIG_FILTER_TARGET_VALUE,
    CONFIG_TYPE,
    FILTER_TYPE_ISIN,
)
from data_validation.query_builder.query_builder import from_hex
from data_validation.validation_builder import ConfigManager, ValidationBuilder


def test_snowflake_splits_large_non_constant_in_lists():
    """Test that Snowflake splits large non-constant IN lists into multiple OR clauses."""
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    # Create 51 FROM_HEX values (exceeds Snowflake's 50 non-constant limit)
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

    # Verify the WHERE clause is properly formed
    assert sql.startswith("WHERE ")
    
    # Extract the filter part (remove "WHERE ")
    filter_part = sql.replace("WHERE ", "")
    
    # Should be wrapped in parentheses and contain OR
    assert filter_part.startswith("(")
    assert filter_part.endswith(")")
    assert " OR " in filter_part
    
    # Remove outer parentheses and split by OR
    inner_part = filter_part[1:-1]
    parts = inner_part.split(" OR ")
    
    # Should have 2 parts (51 values split into 50 + 1)
    assert len(parts) == 2
    
    # Each part should be an IN clause
    assert all(" IN (" in p for p in parts)
    
    # First part should have 50 FROM_HEX calls, second should have 1
    assert parts[0].count("FROM_HEX(") == 50
    assert parts[1].count("FROM_HEX(") == 1


def test_snowflake_splits_very_large_non_constant_in_lists():
    """Test that Snowflake splits very large non-constant IN lists (e.g., 125 items)."""
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    # Create 125 FROM_HEX values (requires 3 chunks: 50 + 50 + 25)
    values = [from_hex(f"{i:064x}") for i in range(125)]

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
    
    # Extract the filter part
    filter_part = sql.replace("WHERE ", "")
    inner_part = filter_part[1:-1]
    parts = inner_part.split(" OR ")
    
    # Should have 3 parts (125 values split into 50 + 50 + 25)
    assert len(parts) == 3
    
    # Verify the distribution
    assert parts[0].count("FROM_HEX(") == 50
    assert parts[1].count("FROM_HEX(") == 50
    assert parts[2].count("FROM_HEX(") == 25


def test_snowflake_small_non_constant_in_list_not_split():
    """Test that Snowflake does NOT split small non-constant IN lists (<= 50 items)."""
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    # Create 50 FROM_HEX values (exactly at the limit, should not split)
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

    sql = vb.compile_where_sql(side="source", table_alias="t7")
    
    # Should be a simple IN clause without OR
    assert " OR " not in sql
    assert sql.startswith("WHERE t7.`BINARY_ID` IN (")
    assert sql.count("FROM_HEX(") == 50


def test_bigquery_large_non_constant_in_list_not_split():
    """Test that BigQuery does NOT split large non-constant IN lists (no Snowflake limitation)."""
    source = Client(name="bigquery")
    target = Client(name="bigquery")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    # Create 100 FROM_HEX values (would exceed Snowflake limit, but not BigQuery)
    values = [from_hex(f"{i:064x}") for i in range(100)]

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
    
    # Should be a simple IN clause without OR (no splitting for BigQuery)
    assert " OR " not in sql
    assert sql.startswith("WHERE t7.`BINARY_ID` IN (")
    assert sql.count("FROM_HEX(") == 100


def test_snowflake_constant_values_not_split():
    """Test that Snowflake does NOT split large IN lists with constant values."""
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    # Create 100 string values (constant values, no FROM_HEX)
    values = [f"value_{i}" for i in range(100)]

    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "STRING_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            CONFIG_FILTER_TARGET_COLUMN: "STRING_ID",
            CONFIG_FILTER_TARGET_VALUE: values,
        }
    )

    sql = vb.compile_where_sql(side="source", table_alias="t7")
    
    # Should be a simple IN clause without OR (constant values are not affected)
    assert " OR " not in sql
    assert sql.startswith("WHERE t7.`STRING_ID` IN (")
    assert sql.count("'value_") == 100
