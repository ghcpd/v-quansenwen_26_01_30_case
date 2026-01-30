from data_validation.clients import Client
from data_validation.consts import (
    CONFIG_FILTER_SOURCE_COLUMN,
    CONFIG_FILTER_SOURCE_VALUE,
    CONFIG_TYPE,
    FILTER_TYPE_ISIN,
)
from data_validation.query_builder.query_builder import from_hex
from data_validation.validation_builder import ConfigManager, ValidationBuilder


def main() -> None:
    source = Client(name="snowflake")
    target = Client(name="snowflake")
    cm = ConfigManager(source_client=source, target_client=target)
    vb = ValidationBuilder(cm)

    values = [from_hex("4456542d6b65792d34"), from_hex("4456542d6b65792d3130")]
    vb.add_filter(
        {
            CONFIG_TYPE: FILTER_TYPE_ISIN,
            CONFIG_FILTER_SOURCE_COLUMN: "BINARY_ID",
            CONFIG_FILTER_SOURCE_VALUE: values,
            "target_column": "BINARY_ID",
            "target_value": values,
        }
    )

    print(vb.compile_where_sql(side="source", table_alias="t7"))


if __name__ == "__main__":
    main()