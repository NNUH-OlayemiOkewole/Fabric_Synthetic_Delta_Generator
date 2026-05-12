from __future__ import annotations

import argparse

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_report_delta import ServiceReportDelta
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_REPORTS"
SERVICE_INVESTIGATIONS_TABLE_NAME = "ExtractICE_SERVICE_INVESTIGATIONS"
SERVICE_REQUESTS_TABLE_NAME = "ExtractICE_SERVICE_REQUESTS"


def run_service_report_delta(config: RunnerConfig):
    connector = DatabaseConnector(config.server, config.database)

    try:
        print_connected_database(connector)

        print("Reading service report parameters...")
        no_new_inserts, no_changed_rows, no_del_rows = get_table_parameters(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Config Inserts={no_new_inserts}, "
            f"Updates={no_changed_rows}, Deletes={no_del_rows}"
        )
        print(
            "Note: Service report insert volume is currently generated from "
            "missing request/report relationships, preserving existing logic."
        )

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

        print("Loading service request base table...")
        service_request_df = load_table(
            connector=connector,
            config=config,
            table_name=SERVICE_REQUESTS_TABLE_NAME,
            columns="""
                [Service_Request_Index],
                [Service_Provider_ID],
                [Request_Type],
                [Location_Index],
                [Status],
                [Request_ID],
                [Clinician_Index],
                [PatientID],
                [Hospital_Number],
                [Requested_By],
                [DateTime_Of_Request],
                [DateTime_Received]
            """,
        )
        print(f"Service request base table loaded: {len(service_request_df)} rows")

        print("Loading service report base table...")
        service_report_base = load_table(
            connector=connector,
            config=config,
            table_name=TABLE_NAME,
            columns="""
                [Service_Report_Index],
                [Status],
                [Category],
                [Service_Report_Type],
                [Filed],
                [Service_Request_Index],
                [Date_Added],
                [Location_IDX],
                [DateTime_of_Report]
            """,
        )
        print(f"Service report base table loaded: {len(service_report_base)} rows")

        service_report_delta = ServiceReportDelta(
            service_investigations_df=service_investigations_df,
            service_req_df=service_request_df,
            service_reportbase=service_report_base,
            db_connector=connector,
        )

        print("Generating service report inserts...")
        service_report_inserts = service_report_delta.generate_service_reports_df()
        print(f"Service report inserts generated: {len(service_report_inserts)}")

        print("Generating service report updates...")
        service_report_updates = service_report_delta.generate_updates_service_reports(
            no_changed_rows
        )
        print(f"Service report updates generated: {len(service_report_updates)}")

        print("Generating service report deletes...")
        service_report_deletes = service_report_delta.generate_del_service_reports(
            no_del_rows
        )
        print(f"Service report deletes generated: {len(service_report_deletes)}")

        print("Merging service report delta rows...")
        merged_service_reports = service_report_delta.merged_service_reports(
            insertsServReports=service_report_inserts,
            updateServReports=service_report_updates,
            delServReports=service_report_deletes,
        )
        print(f"Merged service report delta rows: {len(merged_service_reports)}")

        print("Writing service report delta rows to stream table...")
        service_report_delta.write_to_db(merged_service_reports)
        print("Service report delta completed successfully.")

        return merged_service_reports

    finally:
        connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service report synthetic delta generation."
    )
    add_common_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)
    run_service_report_delta(config)


if __name__ == "__main__":
    main()