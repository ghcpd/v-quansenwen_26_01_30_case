from __future__ import annotations

from data_validation import consts
from data_validation.query_builder.query_builder import FilterField


def list_to_sublists(id_list: list, max_size: int) -> list:
    return [id_list[i : i + max_size] for i in range(0, len(id_list), max_size)]


class ConfigManager:
    def __init__(self, source_client, target_client):
        self.source_client = source_client
        self.target_client = target_client


class ValidationBuilder:
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.source_client = config_manager.source_client
        self.target_client = config_manager.target_client
        self.source_filters: list[FilterField] = []
        self.target_filters: list[FilterField] = []

    def add_filter(self, filter_field: dict) -> None:
        ftype = filter_field[consts.CONFIG_TYPE]

        if ftype == consts.FILTER_TYPE_CUSTOM:
            self.source_filters.append(FilterField.custom(filter_field["source"]))
            self.target_filters.append(FilterField.custom(filter_field["target"]))
            return

        if ftype == consts.FILTER_TYPE_EQUALS:
            self.source_filters.append(
                FilterField.equals(
                    filter_field[consts.CONFIG_FILTER_SOURCE_COLUMN],
                    filter_field[consts.CONFIG_FILTER_SOURCE_VALUE],
                )
            )
            self.target_filters.append(
                FilterField.equals(
                    filter_field[consts.CONFIG_FILTER_TARGET_COLUMN],
                    filter_field[consts.CONFIG_FILTER_TARGET_VALUE],
                )
            )
            return

        if ftype == consts.FILTER_TYPE_ISIN:
            self.source_filters.append(
                FilterField.isin(
                    filter_field[consts.CONFIG_FILTER_SOURCE_COLUMN],
                    filter_field[consts.CONFIG_FILTER_SOURCE_VALUE],
                )
            )
            self.target_filters.append(
                FilterField.isin(
                    filter_field[consts.CONFIG_FILTER_TARGET_COLUMN],
                    filter_field[consts.CONFIG_FILTER_TARGET_VALUE],
                )
            )
            return

        raise ValueError(f"Unknown filter type: {ftype}")

    def compile_where_sql(self, side: str, table_alias: str) -> str:
        if side not in ("source", "target"):
            raise ValueError("side must be 'source' or 'target'")

        if side == "source":
            client_name = self.source_client.name
            filters = self.source_filters
        else:
            client_name = self.target_client.name
            filters = self.target_filters

        if not filters:
            return ""

        parts = [f.compile(table_alias=table_alias, client_name=client_name) for f in filters]
        return "WHERE " + " AND ".join(parts)