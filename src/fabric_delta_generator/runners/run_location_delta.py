from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.location_delta import LocationDelta
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_LOCATION"
SERVICE_USER_TABLE_NAME = "ExtractICE_SERVICE_USER"


def run_location_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading location parameters...")
        no_new_inserts, _no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Deletes={no_del_rows}"
        )

        print("Loading location base table...")
        location_df = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
            columns="""
                [Location_Index],
                [Location_Specialty],
                [Clinic_purpose],
                [Location_Nat_Code],
                [Master_Record],
                [Location_active],
                [Organisation_Code],
                [Contact_Name],
                [Master_Location_Index],
                [Clinic_Name],
                [RecordDateTime]
            """,
        )
        print(f"Location base table loaded: {len(location_df)} rows")

        print("Loading service user base table...")
        service_user_df = load_table(
            connector=connector,
            config=config,
            table_name=SERVICE_USER_TABLE_NAME,
        )
        print(f"Service user base table loaded: {len(service_user_df)} rows")

        location_delta = LocationDelta(
            unit=no_new_inserts,
            service_user_df=service_user_df,
            db_connector=connector,
            baseLocation=location_df,
        )

        print("Generating location inserts...")
        location_inserts = location_delta.generate_insert_location_df(
            num_units=no_new_inserts,
            start_time=config.start_time,
        )
        print(f"Location inserts generated: {len(location_inserts)}")

        print("Generating location deletes...")
        location_deletes = location_delta.generate_del_location_data(no_del_rows)
        print(f"Location deletes generated: {len(location_deletes)}")

        print("Merging location delta rows...")
        merged_locations = location_delta.merged_location_data(
            insertedLocation=location_inserts,
            delLocation=location_deletes,
        )
        print(f"Merged location delta rows: {len(merged_locations)}")

        print("Writing location delta rows to stream table...")
        location_delta.write_to_db(merged_locations)
        print("Location delta completed successfully.")

        return merged_locations

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run location synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_location_delta(config)


if __name__ == "__main__":
    main()