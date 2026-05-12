import pandas as pd
import numpy as np
from faker import Faker
import pyodbc
import random
import datetime
import math
from fabric_delta_generator.db.sql_connector import DatabaseConnector
from fabric_delta_generator.core.timediff import Timediff





class patientUpdates:

    def __init__(self, db_connector, basePatientTable):
        self.fake = Faker('en_GB')
        self.db_connector = db_connector
        self.basePatientTable = basePatientTable

    # load the last files from the base table in the datagenerator schema
    # def loadBaseData(self, sql_Query):
    #    # sql_Query = """SELECT TOP (500) * FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_PATIENT]"""
    #     base_df = pd.read_sql(sql_Query, conn)
    #     return base_df
    
    #Generates changes in the base table based on a random no of rows => noChangdRows
    def modifyPatientBase(self, noChangedRows):
        changedPatCols = ['Surname', 'Midname', 'Forename', 'Registered_GP']  # Set columns to change
        random_indices = np.random.choice(self.basePatientTable.index, size=  noChangedRows, replace=False)  # Size indicates no of rows we're changing
        random_cols = np.array(np.random.choice(changedPatCols, size=1))

        self.basePatientTable['Changed'] = False  # Add a column to indicate changes

        for idx in random_indices:
            if random_cols[0] == 'Surname':
                self.basePatientTable.at[idx, random_cols[0]] = self.fake.last_name()
                self.basePatientTable.at[idx, 'Changed'] = True
            elif random_cols[0] == 'Midname':
                self.basePatientTable.at[idx, random_cols[0]] = self.fake.first_name()
                self.basePatientTable.at[idx, 'Changed'] = True
            elif random_cols[0] == 'Forename':
                self.basePatientTable.at[idx, random_cols[0]] = self.fake.first_name()
                self.basePatientTable.at[idx, 'Changed'] = True
            else:
                self.basePatientTable.at[idx, random_cols[0]] = 'G' + str(np.random.randint(7000000, 9999999))
                self.basePatientTable.at[idx, 'Changed'] = True

        return self.basePatientTable[self.basePatientTable['Changed'] == True]
    
    #Generate new inserts for the patient table based on the number of units specificed
        
    def generatePatientInserts(self, units, time_input, existing_nhs_numbers, old_patient_df):
        def generate_unique_nhs(existing_nhs_numbers):
            while True:
                nhs_number = self.fake.pyint(min_value=4000000000, max_value=6999999999)
                if nhs_number not in existing_nhs_numbers:
                    existing_nhs_numbers.add(nhs_number)
                    return nhs_number

        data = {
            'New_NHS_Number': [generate_unique_nhs(existing_nhs_numbers) for _ in range(units)],
            'Forename': [self.fake.first_name() for _ in range(units)],
            'Surname': [self.fake.last_name() for _ in range(units)],
            'Midname': [self.fake.first_name() for _ in range(units)],
            'Date_of_Birth': [self.fake.date_of_birth(minimum_age=0, maximum_age=100) for _ in range(units)],
            'ssn': ['None' for _ in range(units)],
            'Master_Record': [self.fake.boolean(chance_of_getting_true=87) for _ in range(units)],
            'Marital_status': [random.choice([0, 1, 2, 3, 4, 9]) for _ in range(units)],
            'Deceased_flag': [self.fake.boolean(chance_of_getting_true=25) for _ in range(units)],
            'NNN_Status_Indicator': [random.choice([1.0, 'nan', 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]) for _ in range(units)],
            'Date_of_death': ['nan' for _ in range(units)]
        }

        patient_df = pd.DataFrame(data)
        patient_df.index = range(len(old_patient_df['PatientID']), len(old_patient_df['PatientID']) + units)
        patient_df.index.name = 'PatientID'
        patient_df = patient_df.reset_index()

        # Calculate age
        today = pd.to_datetime(datetime.date.today())

        patient_df['Date_of_death'] = pd.to_datetime(patient_df['Date_of_death'], errors='coerce')

        days_interval = np.random.randint(30, 32850, size=patient_df['Deceased_flag'].sum())

        patient_df['Date_of_Birth'] = pd.to_datetime(patient_df['Date_of_Birth'])

        # Assign date of death if deceased
        patient_df.loc[patient_df['Deceased_flag'] == True, 'Date_of_death'] = patient_df.loc[patient_df['Deceased_flag'] == True, 'Date_of_Birth'].values + pd.to_timedelta(days_interval, unit='D')
        patient_df.loc[patient_df['Deceased_flag'] == False, 'Date_of_death'] = np.nan

        patient_df.loc[pd.to_datetime(patient_df['Date_of_death']) > today, 'Date_of_death'] = today

        patient_df['Age'] = patient_df.apply(
            lambda row: (row['Date_of_death'] if pd.notnull(row['Date_of_death']) else today).year - row['Date_of_Birth'].year
            - ((row['Date_of_death'] if pd.notnull(row['Date_of_death']) else today).month < row['Date_of_Birth'].month
            or ((row['Date_of_death'] if pd.notnull(row['Date_of_death']) else today).month == row['Date_of_Birth'].month
            and (row['Date_of_death'] if pd.notnull(row['Date_of_death']) else today).day < row['Date_of_Birth'].day)),
            axis=1
        )

        # Ensure no underage is married
        patient_df.loc[patient_df['Age'] <= 16, 'Marital_status'] = 0

        # Generate the Registered_GP column based on the condition
        patient_df['Registered_GP'] = None  # Initialize the column with None
        patient_df['Practise_ID'] = None

        # Assign the Practise_GP value where NNN_Status_Indicator is 1.0
        patient_df.loc[patient_df['NNN_Status_Indicator'] == 1.0, 'Registered_GP'] = patient_df.apply(
            lambda row: 'G' + str(random.randint(7000000, 9999999)), axis=1
        )

        patient_df.loc[patient_df['NNN_Status_Indicator'] == 1.0, 'Practise_ID'] = patient_df.apply(
            lambda row: 'D' + str(random.randint(82000, 82100)), axis=1
        )

        timediff = Timediff(time_input, 60, 600)
        time_list = timediff.generate_time_list(units)

        patient_df['RecordDateTime'] = time_list

        return patient_df
    
    def generate_del_patient_data(self, noDelRows):

        randomIndices = np.random.choice(self.basePatientTable.index, size=noDelRows, replace=False)

        for i, idx in enumerate(randomIndices):
            self.basePatientTable.at[idx, 'DelFlag'] = 'D'
        
        return self.basePatientTable.loc[self.basePatientTable['DelFlag'] == 'D']
    
    #mergers the updated and new inserts into a single table for onward transfer to SQL DB

    def mergerInsertUpdatePatient(self, insert_df1, update_df2, delPatientRecords):
        updated_patient = pd.concat([insert_df1, update_df2, delPatientRecords], ignore_index=True)
        updated_patient = updated_patient.where(pd.notnull(updated_patient), ' ')
        return updated_patient

    #takes merged data output and import to stream schema in the database for patients

    def write_to_db(self, mergeddf):
        cursor = self.db_connector.connection.cursor()

        # Define the chunk size
        chunk_size = 100

        # Iterate over the DataFrame in chunks
        for start in range(0, len(mergeddf), chunk_size):
            end = start + chunk_size
            chunk = mergeddf.iloc[start:end]
            
            for rows in chunk.itertuples(index=False):
                # Check the condition in Python
                # if rows.Changed == True or rows.Changed == ' ':
                query = """INSERT INTO Stream.ExtractICE_PATIENT (
                                PatientID,          
                                New_NHS_Number,      
                                Forename,            
                                Surname,             
                                Midname,             
                                Date_of_Birth,       
                                ssn,                 
                                Master_Record,       
                                Marital_status,      
                                Deceased_flag,       
                                NNN_Status_Indicator,
                                Date_of_death,       
                                Age,                 
                                Registered_GP,       
                                Practise_ID,         
                                RecordDateTime,
                                Changed,
                                DelFlag 
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""" 
                
                values = (
                    rows.PatientID,
                    rows.New_NHS_Number,
                    rows.Forename,
                    rows.Surname,
                    rows.Midname,
                    rows.Date_of_Birth,
                    rows.ssn,
                    rows.Master_Record,
                    rows.Marital_status,
                    rows.Deceased_flag,
                    rows.NNN_Status_Indicator,
                    rows.Date_of_death,
                    rows.Age,
                    rows.Registered_GP,
                    rows.Practise_ID,
                    rows.RecordDateTime,
                    rows.Changed,
                    rows.DelFlag
                )
                
                cursor.execute(query, values)

        # Commit the query to ensure permanency of changed data
            self.db_connector.connection.commit()

        cursor.close()

    