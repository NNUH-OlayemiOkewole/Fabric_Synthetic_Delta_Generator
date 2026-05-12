import pandas as pd
import random
import datetime
import pyodbc
from faker import Faker
import numpy as np
from fabric_delta_generator.core.timediff import Timediff

class ServiceSamples:
    def __init__(self, db_connector, base_df, start_time, interval, max_seconds):
        #self.connection = self.connect_to_db(server, database)
        self.db_connector = db_connector
        self.start_time = start_time
        self.interval = interval
        self.max_seconds = max_seconds
        self.base_df = base_df

    # def connect_to_db(self, server, database):
    #     """Establish a database connection."""
    #     connection_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes'
    #     return pyodbc.connect(connection_str)

    def insert_service_sample_df(self, unit):
        fake = Faker('en_GB')
        #Faker.seed(seed)

        min_val = self.base_df['Sample_Index'].max() + 1

        data = {
            'Sample_Index': list(range(min_val, min_val + unit)),
        }

        insert_service_sample_df = pd.DataFrame(data)

        timediff = Timediff(self.start_time, self.interval, self.max_seconds)
        time_list = timediff.generate_time_list(unit)
        insert_service_sample_df['Collection_DateTime'] = pd.to_datetime(time_list)
        insert_service_sample_df['Collection_DateTimeReceived'] = insert_service_sample_df['Collection_DateTime'] + pd.to_timedelta(
            [datetime.timedelta(seconds=random.randint(0, self.max_seconds)) for _ in range(len(insert_service_sample_df))]
        )

        return insert_service_sample_df
    
    def update_service_sample_df(self, noChangedRows):
        random_indices = np.random.choice(self.base_df.index, size=noChangedRows, replace=False)
        timediff = Timediff(self.start_time, self.interval, self.max_seconds)
        time_list = timediff.generate_time_list(noChangedRows)
        time_list = pd.to_datetime(time_list)
        

        for i, idx in enumerate(random_indices):
                self.base_df.at[idx, 'Collection_DateTime'] = time_list[i]
                self.base_df.at[idx, 'Changed'] = True

                random_seconds = random.randint(0, self.max_seconds)
                delta = pd.to_timedelta(random_seconds, unit='s')
                self.base_df.at[idx, 'Collection_DateTimeReceived'] = self.base_df.at[idx, 'Collection_DateTime'] + delta

       
                
        return self.base_df[self.base_df['Changed'] == True]
    
    def del_service_sample(self, noDelRows):
         randomIndices = np.random.choice(self.base_df.index, size=noDelRows, replace=False)

         for i, idx in enumerate(randomIndices):
              self.base_df.at[idx, 'DelFlag'] = 'D'

         return self.base_df.loc[self.base_df['DelFlag'] == 'D']

    
    def merged_service_samples(self, SampleInserts, sampleUpdates, delServSamples):
         
         merged_sample_Samples = pd.concat([SampleInserts, sampleUpdates, delServSamples], ignore_index=True)
         merged_sample_Samples = merged_sample_Samples.where(pd.notnull(merged_sample_Samples), ' ')

         return merged_sample_Samples


    # def write_to_db(self, merged_service_sample_df):
    #     cursor = self.db_connector.connection.cursor()
    #     chunk_size = 100

    #     for start in range(0, len(merged_service_sample_df), chunk_size):
    #         end = start + chunk_size
    #         chunk = merged_service_sample_df.iloc[start:end]

    #         for rows in chunk.itertuples():
    #             query = """INSERT INTO Stream.ExtractICE_SERVICE_SAMPLES(
    #                             Sample_Index,
    #                             Collection_DateTime,
    #                             Collection_DateTimeReceived,
    #                             Changed,
    #                             DelFlag
    #                         ) VALUES (?, ?, ?, ?, ?)"""

    #             values = (
    #                 rows.Sample_Index,
    #                 rows.Collection_DateTime,
    #                 rows.Collection_DateTimeReceived,
    #                 rows.Changed,
    #                 rows.DelFlag
    #             )
    #             values = tuple(value if value is not None else '' for value in values)

    #             cursor.execute(query, values)

    #         self.db_connector.connection.commit()
    #     cursor.close()

    def write_to_db(self, merged_service_sample_df):

        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True
        chunk_size = 100

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_SAMPLES (
                Sample_Index,
                Collection_DateTime,
                Collection_DateTimeReceived,
                Changed,
                DelFlag
            ) VALUES (?, ?, ?, ?, ?)
        """

        # Define which fields are text-based and should get '' if missing
        text_fields = {'Changed'}  # Add any string-like fields here

        for start in range(0, len(merged_service_sample_df), chunk_size):
            end = start + chunk_size
            chunk = merged_service_sample_df.iloc[start:end]

            values = [
                tuple(
                    '' if getattr(row, col) is None and col in text_fields else getattr(row, col)
                    for col in ['Sample_Index', 'Collection_DateTime', 'Collection_DateTimeReceived', 'Changed', 'DelFlag']
                )
                for row in chunk.itertuples()
            ]

            cursor.executemany(query, values)
            self.db_connector.connection.commit()

        cursor.close()
