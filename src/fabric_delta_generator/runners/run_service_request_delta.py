from __future__ import annotations

import argparse

import pandas as pd

from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.service_request_delta import ServiceRequestGenerator
from fabric_delta_generator.runners.common import (
    RunnerConfig,
    add_common_args,
    config_from_args,
    get_table_parameters,
    load_table,
    print_connected_database,
)

TABLE_NAME = "ExtractICE_SERVICE_REQUESTS"
CLINICIAN_TABLE_NAME = "ExtractICE_ICE_CLINICIAN"
LOCATION_TABLE_NAME = "ExtractICE_LOCATION"
PATIENT_TABLE_NAME = "ExtractICE_PATIENT"


def load_patient_identifiers(
    connector: DatabaseConnector,
    identifier_database: str,
    identifier_schema: str,
    identifier_table: str,
    top_rows: int,
) -> pd.DataFrame:
    """Load patient identifiers from the external identifier database."""

    query = f"""
        SELECT TOP ({top_rows}) *
        FROM [{identifier_database}].[{identifier_schema}].[{identifier_table}]
    """

    return pd.DataFrame(connector.sql_to_df(query))


def run_service_request_delta(
    config: RunnerConfig,
    identifier_database: str = "Extract_ICE",
    identifier_schema: str = "dbo",
    identifier_table: str = "ICEPatientIdentifiers",
    identifier_top_rows: int = 500000,
):
    main_connector = DatabaseConnector(config.server, config.database)
    identifier_connector = DatabaseConnector(config.server, identifier_database)

    try:
        print_connected_database(main_connector)

        print("Reading service request parameters...")
        no_new_inserts, _no_changed_rows, no_del_rows = get_table_parameters(
            connector=main_connector,
            config=config,
            table_name=TABLE_NAME,
        )
        print(
            f"Parameters loaded: Inserts={no_new_inserts}, "
            f"Deletes={no_del_rows}"
        )

        print("Loading service request base table...")
        service_requests_df = load_table(
            connector=main_connector,
            config=config,
            table_name=TABLE_NAME,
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
        print(f"Service request base table loaded: {len(service_requests_df)} rows")

        print("Loading clinician base table...")
        clinician_df = load_table(
            connector=main_connector,
            config=config,
            table_name=CLINICIAN_TABLE_NAME,
        )
        print(f"Clinician base table loaded: {len(clinician_df)} rows")

        print("Loading location base table...")
        location_df = load_table(
            connector=main_connector,
            config=config,
            table_name=LOCATION_TABLE_NAME,
        )
        print(f"Location base table loaded: {len(location_df)} rows")

        print("Loading patient base table...")
        patient_df = load_table(
            connector=main_connector,
            config=config,
            table_name=PATIENT_TABLE_NAME,
        )
        print(f"Patient base table loaded: {len(patient_df)} rows")

        print("Loading patient identifiers...")
        patient_identifiers_df = load_patient_identifiers(
            connector=identifier_connector,
            identifier_database=identifier_database,
            identifier_schema=identifier_schema,
            identifier_table=identifier_table,
            top_rows=identifier_top_rows,
        )
        print(f"Patient identifiers loaded: {len(patient_identifiers_df)} rows")

        service_request_delta = ServiceRequestGenerator(
            unit=no_new_inserts,
            service_requests_df=service_requests_df,
            ice_clinician_df=clinician_df,
            ice_location_df=location_df,
            patient_df=patient_df,
            ice_patient_identifiers_df=patient_identifiers_df,
            db_connector=main_connector,
        )

        print("Generating service request inserts...")
        service_request_inserts = service_request_delta.generate_service_request_df()
        print(f"Service request inserts generated: {len(service_request_inserts)}")

        print("Generating service request deletes...")
        service_request_deletes = service_request_delta.generate_del_servRequest_df(
            no_del_rows
        )
        print(f"Service request deletes generated: {len(service_request_deletes)}")

        print("Merging service request delta rows...")
        merged_service_requests = service_request_delta.merge_servReq_df(
            serveInserts=service_request_inserts,
            serveDel=service_request_deletes,
        )
        print(f"Merged service request delta rows: {len(merged_service_requests)}")

        print("Writing service request delta rows to stream table...")
        service_request_delta.write_to_db(merged_service_requests)
        print("Service request delta completed successfully.")

        return merged_service_requests

    finally:
        main_connector.close_connection()
        identifier_connector.close_connection()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run service request synthetic delta generation."
    )

    add_common_args(parser)

    parser.add_argument(
        "--identifier-database",
        default="Extract_ICE",
        help="Database containing patient identifier source data.",
    )

    parser.add_argument(
        "--identifier-schema",
        default="dbo",
        help="Schema containing patient identifier source data.",
    )

    parser.add_argument(
        "--identifier-table",
        default="ICEPatientIdentifiers",
        help="Patient identifier source table name.",
    )

    parser.add_argument(
        "--identifier-top-rows",
        type=int,
        default=500000,
        help="Maximum number of identifier rows to load.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = config_from_args(args)

    run_service_request_delta(
        config=config,
        identifier_database=args.identifier_database,
        identifier_schema=args.identifier_schema,
        identifier_table=args.identifier_table,
        identifier_top_rows=args.identifier_top_rows,
    )


if __name__ == "__main__":
    main()