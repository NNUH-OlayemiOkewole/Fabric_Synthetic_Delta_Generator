from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_result_delta import ServiceResultGenerator
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_RESULTS"
SERVICE_INVESTIGATIONS_TABLE_NAME = "ExtractICE_SERVICE_INVESTIGATIONS"
SERVICE_SAMPLES_TABLE_NAME = "ExtractICE_SERVICE_SAMPLES"


def run_service_result_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading service result parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Config Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Config Deletes={no_del_rows}"
        )
        print(
            "Note: Service result inserts are currently generated from "
            "investigations without existing results, and deletes are not "
            "implemented in the existing service result generator."
        )

        print("Loading service result base table...")
        base_service_results_df = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(f"Service result base table loaded: {len(base_service_results_df)} rows")

        print("Loading service investigations base table...")
        service_investigations_df = load_table(
            connector=connector,
            config=config,
            table_name=SERVICE_INVESTIGATIONS_TABLE_NAME,
        )
        print(
            f"Service investigations base table loaded: "
            f"{len(service_investigations_df)} rows"
        )

        print("Loading service samples base table...")
        service_samples_df = load_table(
            connector=connector,
            config=config,
            table_name=SERVICE_SAMPLES_TABLE_NAME,
            columns="""
                [Sample_Index],
                [Collection_DateTime],
                [Collection_DateTimeReceived]
            """,
        )
        print(f"Service samples base table loaded: {len(service_samples_df)} rows")

        service_result_delta = ServiceResultGenerator(
            BaseServResult_df=base_service_results_df,
            Service_Investigations_df=service_investigations_df,
            Service_Sample_df=service_samples_df,
            db_connector=connector,
        )

        print("Generating service result inserts...")
        service_result_inserts = service_result_delta.generate_service_results()
        print(f"Service result inserts generated: {len(service_result_inserts)}")

        print("Generating service result updates...")
        service_result_updates = service_result_delta.generate_update_servResults(
            no_changed_rows
        )
        print(f"Service result updates generated: {len(service_result_updates)}")

        print("Merging service result delta rows...")
        merged_service_results = service_result_delta.merged_servResults(
            insertedServResult=service_result_inserts,
            updatedServeResult=service_result_updates,
        )
        print(f"Merged service result delta rows: {len(merged_service_results)}")

        print("Writing service result delta rows to stream table...")
        service_result_delta.write_to_db(merged_service_results)
        print("Service result delta completed successfully.")

        return merged_service_results

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service result synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_service_result_delta(config)


if __name__ == "__main__":
    main()