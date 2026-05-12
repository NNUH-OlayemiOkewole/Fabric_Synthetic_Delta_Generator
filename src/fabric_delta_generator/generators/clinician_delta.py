import pandas as pd
import numpy as np
from faker import Faker
import pyodbc
import random
import datetime
from fabric_delta_generator.core.timediff import Timediff
from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.generators.patient_delta import patientUpdates


class clinicianInserts:
    def __init__(self, db_connector, clinician_df, start_time):
        self.fake = Faker('en_GB')
        #self.cursor = self.conn.cursor()
        self.db_connector = db_connector
        self.clinician_df = clinician_df
        self.start_time = start_time
        self.clin_spec = clinician_df['ClinicianSpecialty'].unique()
        self.timediff = Timediff(self.start_time)
    
    def generate_clinician_data(self, noNewInserts):
    # Initialize Faker with the specified locale
        #self.fake.seed(seed)

        if self.clinician_df is None or 'ClinicianSpecialty' not in self.clinician_df.columns:
            raise ValueError("clinician_df must contain 'ClinicianSpecialty' column.")
        
        #clin_spec = self.clinician_df['ClinicianSpecialty'].unique()

        min_val = self.clinician_df['ClinicianID'].max() + 1

    # Generate the data
        data = {
            'ClinicianNationalCode': [random.choice(['00', '07', '09F', '11E', '13K']) + str(self.fake.random_number(digits=4)) 
                                        + random.choice(['E', 'O', 'A', 'C']) for _ in range(noNewInserts)],
            'ClinicianName': [self.fake.name() for _ in range(noNewInserts)],
            'ClinicianSpecialty': [random.choice(self.clin_spec) for _ in range(noNewInserts)],
            'ClinicianEmailAddress': ['None' for _ in range(noNewInserts)],
            'IsNNUHClinician': [self.fake.boolean(chance_of_getting_true=1) for _ in range(noNewInserts)],
            'User_Name': ['None' for _ in range(noNewInserts)],
            # 'ExtractDateTime': [pd.to_datetime(datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")) for _ in range(noNewInserts)]
        }

        # Create DataFrame
        ICE_Clinician_df = pd.DataFrame(data)
        ICE_Clinician_df.index = range(min_val, min_val + noNewInserts)
        ICE_Clinician_df.index.name = 'ClinicianID'
        ICE_Clinician_df = ICE_Clinician_df.reset_index()
        ICE_Clinician_df.loc[ICE_Clinician_df['IsNNUHClinician'] == False, 'IsNNUHClinician'] = 'No'
        ICE_Clinician_df.loc[ICE_Clinician_df['IsNNUHClinician'] == True, 'IsNNUHClinician'] = 'Yes'

        # Generate time list
        time_list = self.timediff.generate_time_list(len(ICE_Clinician_df))
        ICE_Clinician_df['RecordDateTime'] = time_list

        return ICE_Clinician_df
    
    def generate_updated_clinician_data(self, noChangedRows):
        random_indices = np.random.choice(self.clinician_df.index, size=noChangedRows, replace=False)
        self.clinician_df['Changed'] = False
        time_list = self.timediff.generate_time_list(len(random_indices))


        for i, idx in enumerate(random_indices):
            self.clinician_df.at[idx, 'ClinicianNationalCode'] = random.choice(['00', '07', '09F', '11E', '13K']) + str(self.fake.random_number(digits=4)) + random.choice(['E', 'O', 'A', 'C'])
            self.clinician_df.at[idx, 'ClinicianSpecialty'] = random.choice(self.clin_spec)
            self.clinician_df.at[idx, 'RecordDateTime'] = time_list[i]
            self.clinician_df.at[idx, 'Changed'] = True

        return self.clinician_df.loc[self.clinician_df['Changed'] == True]
    
    
    def generate_del_clinician_data(self, noDelRows):

        randomIndices = np.random.choice(self.clinician_df.index, size=noDelRows, replace=False)

        for i, idx in enumerate(randomIndices):
            self.clinician_df.at[idx, 'DelFlag'] = 'D'
        
        return self.clinician_df.loc[self.clinician_df['DelFlag'] == 'D']


    def merged_clinician_data(self, insertedClinian, UpdatedClinician, delClinician):
        mergedClinician_df = pd.concat([insertedClinian, UpdatedClinician, delClinician], ignore_index=True)
        mergedClinician_df = mergedClinician_df.where(pd.notnull(mergedClinician_df), ' ')

        return mergedClinician_df

    
    def write_to_db(self, inserts_clinician_data):
        cursor = self.db_connector.connection.cursor()
        chunk_size = 100

        # Iterate over the DataFrame in chunks
        for start in range(0, len(inserts_clinician_data), chunk_size):
            end = start + chunk_size
            chunk = inserts_clinician_data.iloc[start:end]
            
            for rows in chunk.itertuples():
                query = """INSERT INTO Stream.ExtractICE_ICE_CLINICIAN (
                                ClinicianID,              
                                ClinicianNationalCode,    
                                ClinicianName,            
                                ClinicianSpecialty,      
                                ClinicianEmailAddress,   
                                IsNNUHClinician,         
                                User_Name,                
                                RecordDateTime,
                                Changed,
                                DelFlag     
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""" 
                
                values = (
                    rows.ClinicianID,
                    rows.ClinicianNationalCode,
                    rows.ClinicianName,
                    rows.ClinicianSpecialty,
                    rows.ClinicianEmailAddress,
                    rows.IsNNUHClinician,
                    rows.User_Name,
                    rows.RecordDateTime,
                    rows.Changed,
                    rows.DelFlag
                )
                
                cursor.execute(query, values)
        
        # Commit the transaction after all inserts
        self.db_connector.connection.commit()

        cursor.close()