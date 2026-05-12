import pandas as pd
import random
import datetime
import pyodbc
from faker import Faker
import numpy as np
from fabric_delta_generator.core.timediff import Timediff

class ServiceRequestGenerator:
    def __init__(self, unit, service_requests_df, ice_clinician_df, ice_location_df, patient_df, ice_patient_identifiers_df, db_connector):
        self.unit = unit
        self.service_requests_df = service_requests_df
        self.ice_clinician_df = ice_clinician_df
        self.ice_location_df = ice_location_df
        self.patient_df = patient_df
        self.ice_patient_identifiers_df = ice_patient_identifiers_df
        #self.fake = Faker('en_GB')
        self.db_connector = db_connector

    # def connect_to_db(self, server, database):
    #     """Establish a database connection."""
    #     connection_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes'
    #     return pyodbc.connect(connection_str)
    
    def generate_service_request_df(self):
        """Generate a DataFrame for service requests."""
        #Faker.seed(24)

        serve_providers = self.service_requests_df['Service_Provider_ID'].unique()
        serve_providers_weights = self.service_requests_df['Service_Provider_ID'].value_counts(normalize=True)
        min_value = self.service_requests_df['Service_Request_Index'].max() + 1

        status = self.service_requests_df['Status'].unique()
        status_weights = self.service_requests_df['Status'].value_counts(normalize=True)

        data = {
            'Service_Request_Index': range(min_value, min_value + self.unit),
            'Service_Provider_ID': random.choices(serve_providers, weights=serve_providers_weights, k=self.unit),
            'Request_Type': ['MEDREQ'] * self.unit,
            'Location_Index': random.choices(self.ice_location_df['Location_Index'], k=self.unit),
            'Status': random.choices(status, weights=status_weights, k=self.unit)
        }

        service_req_df = pd.DataFrame(data)

        # Generate additional fields
        sample_index = []
        clinician_index = []
        patient_index = []
        hosp_num_index = []
        nhs_no_index = []
        requester_index = []
        current_index = int(self.service_requests_df['Request_ID'].max()) + 1

        for _ in range(self.unit):
            repeat_times = random.randint(1, 2)
            current_cindex = random.choice(self.ice_clinician_df['ClinicianID'])
            current_pindex = random.choice(self.patient_df['PatientID'])
            current_hindex = random.choice(self.ice_patient_identifiers_df['HospitalNumber'])
            current_nhs_index = random.choice(self.patient_df['New_NHS_Number'])
            current_rindex = random.randint(1, 46587)

            sample_index.extend([current_index] * repeat_times)
            clinician_index.extend([current_cindex] * repeat_times)
            patient_index.extend([current_pindex] * repeat_times)
            hosp_num_index.extend([current_hindex] * repeat_times)
            nhs_no_index.extend([current_nhs_index] * repeat_times)
            requester_index.extend([current_rindex] * repeat_times)
            current_index += 1

        service_req_df['Request_ID'] = sample_index[:self.unit]
        service_req_df['Clinician_Index'] = clinician_index[:self.unit]
        service_req_df['PatientID'] = patient_index[:self.unit]
        service_req_df['Hospital_Number'] = hosp_num_index[:self.unit]
        service_req_df['Requested_By'] = requester_index[:self.unit]
        service_req_df['Location_Index'] = self.ice_location_df['Location_Index'][:self.unit]

        timediff = Timediff(datetime.datetime.now() - datetime.timedelta(days=1))
        time_list = timediff.generate_time_list(len(service_req_df))

        service_req_df['DateTime_Of_Request'] = time_list
        service_req_df['DateTime_Received'] = service_req_df['DateTime_Of_Request'] + pd.to_timedelta(random.randint(0, 8867), unit='s')

        # Update Request_ID for specific Service_Provider_IDs
        service_req_df.loc[service_req_df['Service_Provider_ID'].isin([58, 185, 190]), 'Request_ID'] = ' '

        return service_req_df 


    def generate_del_servRequest_df(self, noDelRows):
        randomIndice = np.random.choice(self.service_requests_df.index, size=noDelRows, replace=False)

        for _, idx in enumerate(randomIndice):
            self.service_requests_df.at[idx, 'DelFlag'] = 'D'

        return self.service_requests_df.loc[self.service_requests_df['DelFlag'] == 'D']
    
    
    def merge_servReq_df(self, serveInserts, serveDel):
        mergedServInvest = pd.concat([serveInserts, serveDel], ignore_index = True)
        mergedServInvest = mergedServInvest.where(pd.notnull(mergedServInvest), ' ')
        return mergedServInvest
    

    def write_to_db(self, service_req_df):
        """Write the DataFrame to the database."""
        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True  # This improves performance for large inserts
        chunk_size = 100

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_REQUESTS (
                Service_Request_Index,
                Service_Provider_ID,
                Request_Type,
                Location_Index,
                Status,
                Request_ID,
                Clinician_Index,
                PatientID,
                Hospital_Number,
                Requested_By,
                DateTime_Of_Request,
                DateTime_Received,
                DelFlag
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        # Iterate over the DataFrame in chunks
        for start in range(0, len(service_req_df), chunk_size):
            end = start + chunk_size
            chunk = service_req_df.iloc[start:end]

            # Collect the rows as tuples
            values = [
                (
                    row.Service_Request_Index,
                    row.Service_Provider_ID,
                    row.Request_Type,
                    row.Location_Index,
                    row.Status,
                    row.Request_ID,
                    row.Clinician_Index,
                    row.PatientID,
                    row.Hospital_Number,
                    row.Requested_By,
                    row.DateTime_Of_Request,
                    row.DateTime_Received,
                    row.DelFlag
                )
                for row in chunk.itertuples(index=False)
            ]

            # Execute all insertions in a single batch
            cursor.executemany(query, values)
            self.db_connector.connection.commit()

        cursor.close()

