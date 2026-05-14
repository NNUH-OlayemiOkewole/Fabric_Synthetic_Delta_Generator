import pandas as pd
import numpy as np
from faker import Faker
import pyodbc
import random
import datetime
from fabric_delta_generator.core.timediff import Timediff
from fabric_delta_generator.db.sql_connector import DatabaseConnector

class serviceInvestigationsInserts:
     def __init__(self, db_connector, existing_df):
        self.fake = Faker('en_GB')
        self.db_connector = db_connector
        self.existing_df = existing_df
    
    def generate_acronym(self, name):
            words = name.split()
            if len(words[0]) <= 4:
                return words[0].upper() + ''.join([word[0].upper() for word in words[1:] if word[0].isalpha()])
            elif len(words) == 1:
                return words[0]
            elif len(words) == 2:
                return words[0] + words[1]
            else:
                return ''.join([word[0].upper() for word in words if word[0].isalpha()])
    
    
    def generate_service_investigations(self, new_units):

        #self.fake.seed(seed)
        start_index = self.existing_df['Investigation_Index'].max() + 1
        current_report_index = int(self.existing_df['Service_Report_Index'].max()) + 1
        dist_Investigation_Request = self.existing_df['Investigation_Requested'].unique()
 
        data = {
            'Investigation_Requested': [random.choice(dist_Investigation_Request) for _ in range(new_units)],
        }

        new_df = pd.DataFrame(data)
        new_df.index = range(start_index, start_index + new_units)
        new_df.index.name = 'Investigation_Index'
        new_df = new_df.reset_index()
       

        new_df['Investigation_Code'] = new_df['Investigation_Requested'].apply(self.generate_acronym)

        # Generate Service_Report_Index
        service_report_index = []

        for i in range(len(new_df)):
            while len(service_report_index) < new_units:
                repeat_times = random.randint(1, 4)
                service_report_index.extend([current_report_index] * repeat_times)
                current_report_index += 1
            break

        new_df['Service_Report_Index'] = service_report_index[:new_units]

        # Assuming Timediff is a class with a method generate_time_list
        timediff = Timediff(datetime.datetime.today() - datetime.timedelta(days=1))
        time_list = timediff.generate_time_list(len(new_df))
        new_df['RecordDateTime'] = time_list
        return new_df
    
    def generate_updates_investigations(self, noChangedRows):
        random_indices  = np.random.choice(self.existing_df.index, size=noChangedRows, replace=False)
        dist_Investigation_Request = self.existing_df['Investigation_Requested'].unique()
        timediff = Timediff(datetime.datetime.today() - datetime.timedelta(days=1))
        time_list = timediff.generate_time_list(len(random_indices))
        self.existing_df['Changed'] = False


        for i, idx in enumerate(random_indices):
            self.existing_df.at[idx, 'Investigation_Requested'] = random.choice(dist_Investigation_Request)
            self.existing_df.at[idx, 'Investigation_Code'] = self.generate_acronym(self.existing_df.at[idx, 'Investigation_Requested'])
            self.existing_df.at[idx, 'RecordDateTime'] = time_list[i]
            self.existing_df.at[idx, 'Changed'] = True

        return self.existing_df.loc[self.existing_df['Changed'] == True]
    
    def generate_del_servInvest_data(self, noDelRows):

        randomIndices = np.random.choice(self.existing_df.index, size=noDelRows, replace=False)

        for i, idx in enumerate(randomIndices):
            self.existing_df.at[idx, 'DelFlag'] = 'D'
        
        return self.existing_df.loc[self.existing_df['DelFlag'] == 'D']
    
    def merged_update_insert(self, newInserts, newUpdates, delRecords):
        merged_serveInvestigation = pd.concat([newInserts, newUpdates, delRecords], ignore_index=True)
        merged_serveInvestigation = merged_serveInvestigation.where(pd.notnull(merged_serveInvestigation), ' ')

        return merged_serveInvestigation
    
    

    # def write_to_db(self, merged_serveInvestigation):
    #     cursor = self.db_connector.connection.cursor()

    #     # Define the chunk size
    #     chunk_size = 100

    #     # Iterate over the DataFrame in chunks
    #     for start in range(0, len(merged_serveInvestigation), chunk_size):
    #         end = start + chunk_size
    #         chunk = merged_serveInvestigation.iloc[start:end]
            
    #         for rows in chunk.itertuples():
    #               query = """INSERT INTO Stream.ExtractICE_SERVICE_INVESTIGATIONS (
    #                             Investigation_Index              
    #                             ,Investigation_Requested    
    #                             ,Investigation_Code            
    #                             ,Service_Report_Index      
    #                             ,RecordDateTime
    #                             ,Changed
    #                             ,DelFlag   
    #                         ) VALUES (?, ?, ?, ?, ?, ?, ?)""" 
                
    #               values = (
    #                 rows.Investigation_Index,
    #                 rows.Investigation_Requested,
    #                 rows.Investigation_Code,
    #                 rows.Service_Report_Index,
    #                 rows.RecordDateTime,
    #                 rows.Changed,
    #                 rows.DelFlag
    #             )
                  
    #               cursor.execute(query, values)

    #         self.db_connector.connection.commit()

    #     cursor.close()

    def write_to_db(self, merged_serveInvestigation):

        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True
        chunk_size = 100

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_INVESTIGATIONS (
                Investigation_Index,
                Investigation_Requested,
                Investigation_Code,
                Service_Report_Index,
                RecordDateTime,
                Changed,
                DelFlag
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """

        # Define which columns are expected to be strings
        text_fields = {'Investigation_Requested', 'Investigation_Code'}

        for start in range(0, len(merged_serveInvestigation), chunk_size):
            end = start + chunk_size
            chunk = merged_serveInvestigation.iloc[start:end]

            values = [
                tuple(
                    '' if getattr(row, col) is None and col in text_fields else getattr(row, col)
                    for col in [
                        'Investigation_Index',
                        'Investigation_Requested',
                        'Investigation_Code',
                        'Service_Report_Index',
                        'RecordDateTime',
                        'Changed',
                        'DelFlag'
                    ]
                )
                for row in chunk.itertuples()
            ]

            cursor.executemany(query, values)
            self.db_connector.connection.commit()

        cursor.close()
