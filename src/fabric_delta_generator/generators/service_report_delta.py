import pandas as pd
import random
from faker import Faker
import pyodbc
import numpy as np
import datetime


class ServiceReportDelta:
    __slots__ = ['service_investigations_df', 'service_req_df', 'service_reportbase', 'db_connector']
    def __init__(self, service_investigations_df, service_req_df, service_reportbase, db_connector):
        self.service_investigations_df = service_investigations_df
        self.service_req_df = service_req_df
        self.service_reportbase = service_reportbase
        #self.fake = Faker('en_GB')
        #Faker.seed(seed)
        self.db_connector = db_connector 

    # def connect_to_db(self, server, database):
    #     """Establish a database connection."""
    #     connection_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;'
    #     self.connection = pyodbc.connect(connection_str)

    def generate_service_reports_df(self):
        """Generate a DataFrame of service reports."""
       
       #list all request indexes with reports currently
        reportedRequind = set(self.service_reportbase['Service_Request_Index'].unique())
        reportedReportInd = set(self.service_reportbase['Service_Report_Index'].unique())
        min_report_index = self.service_reportbase['Service_Report_Index'].max() + 1

        # Identify indexes without reports using vectorized operations
        noRequestIndex = self.service_req_df.loc[~self.service_req_df['Service_Request_Index'].isin(reportedRequind), 'Service_Request_Index']
        noReportIndex = self.service_investigations_df.loc[~self.service_investigations_df['Service_Report_Index'].isin(reportedReportInd), 'Service_Report_Index']

        # Convert to a sorted list (unique values)
        noRequestIndex = sorted(noRequestIndex.unique())
        unit = len(noRequestIndex)
                

        unit = len(noRequestIndex)
        statweights = self.service_reportbase['Status'].value_counts(dropna=True)
        catweights = self.service_reportbase['Category'].value_counts(dropna=False)
        typeweights = self.service_reportbase['Service_Report_Type'].value_counts(dropna=False)
        filedweights = self.service_reportbase['Filed'].value_counts(dropna=False)

        status_vals = self.service_reportbase['Status'].unique()
        cat_vals =   self.service_reportbase['Category'].unique()
        type_vals = self.service_reportbase['Service_Report_Type'].unique()
        filed_vals = self.service_reportbase['Filed'].unique()


        data = {
                'Service_Request_Index': noRequestIndex,
                'Service_Report_Index': range(min_report_index, min_report_index + unit),
                'Status': random.choices(status_vals, weights=statweights, k=unit),
                'Category': random.choices(cat_vals, weights=catweights, k=unit),
                'Service_Report_Type': random.choices(type_vals, weights=typeweights, k=unit),
                'Filed': random.choices(filed_vals, weights=filedweights, k=unit),
                }

        service_reports_df = pd.DataFrame(data)

        mergedReportInvestigation = pd.merge(service_reports_df, self.service_req_df, on='Service_Request_Index', how='inner')

        service_reports_df['Date_Added'] = mergedReportInvestigation['DateTime_Of_Request']
        service_reports_df['Location_IDX'] = pd.to_numeric(mergedReportInvestigation['Location_Index'], errors='coerce')

        # Add DateTime_of_Report
        random_seconds = np.random.randint(86400, 432000, size=len(service_reports_df))

        service_reports_df['DateTime_of_Report'] = service_reports_df['Date_Added'] + pd.to_timedelta(random_seconds, unit = 's')

        #service_reports_df['DateTime_of_Report'] = service_reports_df['Date_Added'] + pd.to_timedelta(np.random.randint(86400, 432000, size=unit), unit='s')

        # Clean up the DataFrame
        service_reports_df['Service_Request_Index'] = service_reports_df['Service_Request_Index'].fillna(0)
        service_reports_df['Service_Request_Index'] = service_reports_df['Service_Request_Index'].astype(int)
        service_reports_df['Category'] = service_reports_df['Category'].fillna(0)
        service_reports_df['Location_IDX'] = service_reports_df['Location_IDX']

        return service_reports_df
    
    def generate_updates_service_reports(self, noChangeRows):
        randomIndices = np.random.choice(self.service_reportbase.index, size=noChangeRows, replace=False)

        for _, idx in enumerate(randomIndices):
             self.service_reportbase.at[idx, 'Status'] = random.choice(self.service_reportbase['Status'].unique())
             self.service_reportbase.at[idx, 'Category'] = random.choice(self.service_reportbase['Category'].unique())
             self.service_reportbase.at[idx, 'Changed'] = True
        return self.service_reportbase[self.service_reportbase['Changed'] == True]
    
    def generate_del_service_reports(self, noDelRows):
        randomIndices = np.random.choice(self.service_reportbase.index, size=noDelRows, replace=False)

        for _, idx in enumerate(randomIndices):
            self.service_reportbase.at[idx, 'DelFlag'] = 'D'
        return self.service_reportbase[self.service_reportbase['DelFlag'] == 'D']
    
    def merged_service_reports(self, insertsServReports, updateServReports, delServReports):
        mergedServReports = pd.concat([insertsServReports, updateServReports, delServReports], ignore_index=True)
        mergedServReports = mergedServReports.where(pd.notnull(mergedServReports), ' ')

        return mergedServReports
    

    # def write_to_db(self, service_reports_df, chunk_size=100):
    #     """Write the DataFrame to the database in chunks."""
    #     # if self.db_connector is None:
    #     #     raise ValueError("Database connection is not established. Call connect_to_db first.")

    #     cursor = self.db_connector.connection.cursor()

    #     for start in range(0, len(service_reports_df), chunk_size):
    #         end = start + chunk_size
    #         chunk = service_reports_df.iloc[start:end]

    #         for row in chunk.itertuples():
    #             query = """
    #                 INSERT INTO Stream.ExtractICE_SERVICE_REPORTS(
    #                     Service_Report_Index,
    #                     Status,
    #                     Category,
    #                     Service_Report_Type,
    #                     Filed,
    #                     Service_Request_Index,
    #                     Date_Added,
    #                     Location_IDX,
    #                     DateTime_of_Report,
    #                     Changed,
    #                     DelFlag
    #                 ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
                
    #             values = (
    #                 row.Service_Report_Index,
    #                 row.Status,
    #                 row.Category,
    #                 row.Service_Report_Type,
    #                 row.Filed,
    #                 row.Service_Request_Index,
    #                 row.Date_Added,
    #                 row.Location_IDX,
    #                 row.DateTime_of_Report,
    #                 row.Changed,
    #                 row.DelFlag
    #             )

    #            # values = tuple(value if value is not None else '' for value in values)

    #             cursor.execute(query, values)

    #         self.db_connector.connection.commit()

    #     cursor.close()

    def write_to_db(self, service_reports_df, chunk_size=10000):
        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_REPORTS(
                Service_Report_Index,
                Status,
                Category,
                Service_Report_Type,
                Filed,
                Service_Request_Index,
                Date_Added,
                Location_IDX,
                DateTime_of_Report,
                Changed,
                DelFlag
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        # Define max lengths for string columns
        max_lengths = {
            'Status': 10,  # Max length for Status (NVARCHAR(10))
            'Service_Report_Type': 15  # Max length for Service_Report_Type (NVARCHAR(15))
        }

        # Loop through DataFrame in chunks
        for start in range(0, len(service_reports_df), chunk_size):
            end = start + chunk_size
            chunk = service_reports_df.iloc[start:end].copy()

            # Replace NaNs with None for non-string columns
            chunk = chunk.where(pd.notnull(chunk), None)

            # Drop rows where string columns exceed max length
            for col, max_len in max_lengths.items():
                chunk = chunk[chunk[col].apply(lambda x: len(str(x)) <= max_len if isinstance(x, str) else True)]

            # Convert and clean columns to match SQL Server types
            chunk['Status'] = chunk['Status'].astype(str).where(chunk['Status'].notnull(), None)
            chunk['Service_Report_Type'] = chunk['Service_Report_Type'].astype(str).where(chunk['Service_Report_Type'].notnull(), None)
            
            # Handle float and integer types
            # chunk['Category'] = chunk['Category'].apply(lambda x: x if isinstance(x, (float, int)) else None)  # No length validation needed for floats
            # chunk['Filed'] = chunk['Filed'].apply(lambda x: bool(x) if isinstance(x, (bool, int)) else None)  # Convert to boolean (BIT type in SQL Server)
            # chunk['Service_Request_Index'] = chunk['Service_Request_Index'].apply(lambda x: int(x) if isinstance(x, (int, float)) else None)  # Ensure integer
            # chunk['Location_IDX'] = chunk['Location_IDX'].apply(lambda x: int(x) if isinstance(x, (int, float)) else None)  # Ensure integer
            # chunk['Date_Added'] = chunk['Date_Added'].apply(lambda x: pd.to_datetime(x) if pd.notnull(x) else None)  # Convert to datetime
            # chunk['DateTime_of_Report'] = chunk['DateTime_of_Report'].apply(lambda x: pd.to_datetime(x) if pd.notnull(x) else None)  # Convert to datetime


            numeric_cols = ['Category', 'Service_Request_Index', 'Location_IDX']
            for col in numeric_cols:
                chunk[col] = pd.to_numeric(chunk[col], errors='coerce')  # invalid -> NaN
                chunk = chunk.astype(object).where(pd.notnull(chunk), None)  # nullable integer type

            # Convert boolean/bit column
            chunk['Filed'] = pd.to_numeric(chunk['Filed'], errors='coerce').fillna(0).astype(bool)

            # Convert datetime columns
            datetime_cols = ['Date_Added', 'DateTime_of_Report']
            for col in datetime_cols:
                chunk[col] = pd.to_datetime(chunk[col], errors='coerce')  # invalid -> NaT

            # Prepare the values to insert
            values = [
                (
                    row.Service_Report_Index,
                    row.Status,
                    row.Category,
                    row.Service_Report_Type,
                    row.Filed,
                    row.Service_Request_Index,
                    row.Date_Added,
                    row.Location_IDX,
                    row.DateTime_of_Report,
                    row.Changed,
                    row.DelFlag
                )
                for _, row in chunk.iterrows()
            ]

            # Execute the insert in bulk
            cursor.executemany(query, values)
            self.db_connector.connection.commit()

        cursor.close()
