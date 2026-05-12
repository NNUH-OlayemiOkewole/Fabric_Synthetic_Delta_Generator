from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_user_delta import UserService
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_USER"
CLINICIAN_TABLE_NAME = "ExtractICE_ICE_CLINICIAN"


def run_service_user_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading service user parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )

        print("Loading service user base table...")
        service_user_df = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(f"Service user base table loaded: {len(service_user_df)} rows")

        print("Loading clinician base table...")
        clinician_df = load_table(
            connector=connector,
            config=config,
            table_name=CLINICIAN_TABLE_NAME,
        )
        print(f"Clinician base table loaded: {len(clinician_df)} rows")

        service_user_delta = UserService(
            db_connector=connector,
            unit=no_new_inserts,
            service_user_df=service_user_df,
            ice_clinician_df=clinician_df,
            start_time=config.start_time,
        )

        print("Generating service user inserts...")
        user_inserts = service_user_delta.generate_user_dataframe()
        print(f"Service user inserts generated: {len(user_inserts)}")

        print("Generating service user updates...")
        user_updates = service_user_delta.generate_user_update(no_changed_rows)
        print(f"Service user updates generated: {len(user_updates)}")

        print("Generating service user deletes...")
        user_deletes = service_user_delta.generate_del_serveUser_data(no_del_rows)
        print(f"Service user deletes generated: {len(user_deletes)}")

        print("Merging service user delta rows...")
        merged_users = service_user_delta.merge_user_table(
            insertoutput=user_inserts,
            updateoutput=user_updates,
            delOutput=user_deletes,
        )
        print(f"Merged service user delta rows: {len(merged_users)}")

        print("Writing service user delta rows to stream table...")
        service_user_delta.write_to_db(merged_users)
        print("Service user delta completed successfully.")

        return merged_users

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service user synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_service_user_delta(config)


if __name__ == "__main__":
    main()