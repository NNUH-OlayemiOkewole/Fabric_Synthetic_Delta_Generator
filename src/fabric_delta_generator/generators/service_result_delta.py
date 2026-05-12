import pandas as pd
import random
import datetime
import pyodbc
from faker import Faker
import numpy as np
from fabric_delta_generator.core.timediff import Timediff


class ServiceResultGenerator:
    def __init__(self,BaseServResult_df, Service_Investigations_df, Service_Sample_df, db_connector):
        self.Service_Investigations_df = Service_Investigations_df
        self.Service_Sample_df = Service_Sample_df
        #self.service_report_index = service_report_index
        self.BaseServResult_df = BaseServResult_df
        self.fake = Faker('en_GB')
        self.db_connector = db_connector


    def generate_service_results(self):
        
        existing_investigation_ind = list(self.BaseServResult_df['Investigation_Index'].unique())
        new_invest_ind = self.Service_Investigations_df.loc[~self.Service_Investigations_df['Investigation_Index'].isin(existing_investigation_ind), 'Investigation_Index'].sort_values()
        unit = len(new_invest_ind)

        Sample_Index = []
        current_index = self.Service_Sample_df['Sample_Index'].max() + 1
        
        data = {
            'Investigation_Index': [x for x in new_invest_ind],
            'Abnormal_Flag': [self.fake.boolean(chance_of_getting_true=16) for _ in range(unit)]
        }
        
        Service_Results_df = pd.DataFrame(data)
        
        for i in range(unit):
            while len(Sample_Index) < unit:
                repeat_times = random.randint(1, 4)
                Sample_Index.extend([current_index] * repeat_times)
                current_index += 1
            break
        
        Service_Results_df['Sample_Index'] = Sample_Index[:unit]
        Service_Results_df['Date_Added'] = self.Service_Investigations_df['RecordDateTime'][:unit]
        
        return Service_Results_df
    
    def generate_update_servResults(self, noChangedRows):
         randomIndex = np.random.choice(
                self.BaseServResult_df.index,
                size = noChangedRows,
                replace=False
         )

         abnormal_values = np.random.rand(noChangedRows) < 0.16

         self.BaseServResult_df.loc[randomIndex, 'Abnormal_Flag'] = abnormal_values
         self.BaseServResult_df.loc[randomIndex, 'Changed'] = True


         return self.BaseServResult_df.loc[randomIndex]
         
        #  randomIndex = np.random.choice(self.BaseServResult_df.index, size=noChangedRows, replace=False)

        #  for _, idx in enumerate(randomIndex):
        #       self.BaseServResult_df.at[idx, 'Abnormal_Flag'] = self.fake.boolean(chance_of_getting_true=16)
        #       self.BaseServResult_df.at[idx, 'Changed'] = True

        #  return self.BaseServResult_df[self.BaseServResult_df['Changed'] == True]
         
    def merged_servResults(self, insertedServResult, updatedServeResult):
         mergedServeResult = pd.concat([insertedServResult, updatedServeResult], ignore_index=True)
         mergedServeResult = mergedServeResult.where(pd.notnull(mergedServeResult), ' ')

         return mergedServeResult
    
    def write_to_db(self, mergedservResults):
        """Write the DataFrame to the database in batches."""
        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True  # Enable fast_bulk_inserts
        chunk_size = 100

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_RESULTS (
                Investigation_Index,
                Abnormal_Flag,
                Sample_Index,
                Date_Added,
                Changed
            ) VALUES (?, ?, ?, ?, ?)
        """

        # Iterate over the DataFrame in chunks
        for start in range(0, len(mergedservResults), chunk_size):
            end = start + chunk_size
            chunk = mergedservResults.iloc[start:end]

            # Collect the rows as tuples
            values = [
                (
                    row.Investigation_Index,
                    row.Abnormal_Flag,
                    row.Sample_Index,
                    row.Date_Added,
                    row.Changed
                )
                for row in chunk.itertuples(index=False)
            ]

            # Execute all insertions in a single batch
            cursor.executemany(query, values)
            self.db_connector.connection.commit()  # Commit once per chunk

        cursor.close()

                