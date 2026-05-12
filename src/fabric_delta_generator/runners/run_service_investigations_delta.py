from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_investigations_delta import (
    serviceInvestigationsInserts,
)
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_INVESTIGATIONS"


def run_service_investigations_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading service investigations parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )

        print("Loading service investigations base table...")
        base_investigations = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Service investigations base table loaded: "
            f"{len(base_investigations)} rows"
        )

        investigations_delta = serviceInvestigationsInserts(
            db_connector=connector,
            existing_df=base_investigations,
        )

        print("Generating service investigation inserts...")
        investigation_inserts = investigations_delta.generate_service_investigations(
            no_new_inserts
        )
        print(
            f"Service investigation inserts generated: "
            f"{len(investigation_inserts)}"
        )

        print("Generating service investigation updates...")
        investigation_updates = investigations_delta.generate_updates_investigations(
            no_changed_rows
        )
        print(
            f"Service investigation updates generated: "
            f"{len(investigation_updates)}"
        )

        print("Generating service investigation deletes...")
        investigation_deletes = investigations_delta.generate_del_servInvest_data(
            no_del_rows
        )
        print(
            f"Service investigation deletes generated: "
            f"{len(investigation_deletes)}"
        )

        print("Merging service investigation delta rows...")
        merged_investigations = investigations_delta.merged_update_insert(
            newInserts=investigation_inserts,
            newUpdates=investigation_updates,
            delRecords=investigation_deletes,
        )
        print(f"Merged service investigation delta rows: {len(merged_investigations)}")

        print("Writing service investigation delta rows to stream table...")
        investigations_delta.write_to_db(merged_investigations)
        print("Service investigations delta completed successfully.")

        return merged_investigations

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service investigations synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_service_investigations_delta(config)


if __name__ == "__main__":
    main()