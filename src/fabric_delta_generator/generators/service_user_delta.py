import pandas as pd
import random
import pyodbc
from faker import Faker
import numpy as np
from fabric_delta_generator.core.timediff import Timediff


class UserService:
    def __init__(self, db_connector, unit, service_user_df, ice_clinician_df, start_time):
        self.unit = unit
        self.service_user_df = service_user_df
        self.ice_clinician_df = ice_clinician_df
        self.fake = Faker('en_GB')
        self.user_type_weights = service_user_df['User_Type'].value_counts()
        self.db_connector = db_connector
        self.start_time = start_time

 

    def generate_user_dataframe(self):
        """Generate a DataFrame for ICEService_User."""
        min_value = self.service_user_df['User_Index'].max() + 1
        
        data = {
            'User_Index': list(range(min_value, min_value + self.unit)),
            'User_FullName': [self.fake.name() for _ in range(self.unit)],
            'Organisation': ['RM100' for _ in range(self.unit)],
            'User_Type': [
                random.choices(list(self.service_user_df['User_Type'].unique()), weights=self.user_type_weights, k=1)[0]
                for _ in range(self.unit)
            ],
            'Clinician_Index': [random.choice(self.ice_clinician_df['ClinicianID']) for _ in range(self.unit)]
        }

        ic_service_user_df = pd.DataFrame(data)

        for i in range(self.unit):
            if ic_service_user_df['Clinician_Index'][i] != 0:
                ic_service_user_df.at[i, 'User_FullName'] = self.ice_clinician_df.at[i, 'ClinicianName']

        ic_service_user_df['Email_Address'] = ic_service_user_df['User_FullName'].apply(
            lambda x: f"{x.split(' ', 1)[0]}.{x.split(' ', 1)[1]}@nnuh.nhs.uk"
        )
        ic_service_user_df['User_Name'] = ic_service_user_df.apply(
            lambda row: f"{row['User_FullName'].split(' ', 1)[0]}{row['Clinician_Index']}", axis=1
        )

        timediff = Timediff(self.start_time, 60, 600)
        time_list = timediff.generate_time_list(self.unit)

        ic_service_user_df['Date_Added'] = time_list

        return ic_service_user_df
    
    def generate_user_update(self, noChangedRows):
        changedUserCols = ['User_FullName', 'User_Type', 'Email_Address']  # Set columns to change
        random_indices = np.random.choice(self.service_user_df.index, size=noChangedRows, replace=False)  # Size indicates no of rows we're changing
        random_cols = np.array(np.random.choice(changedUserCols, size=1))

        self.service_user_df['Changed'] = False

        for i, idx in enumerate(random_indices):
            if random_cols[0] == 'User_FullName':
                self.service_user_df.at[idx, random_cols[0]] = self.fake.name()
                self.service_user_df.at[idx, 'Changed'] = True
            elif random_cols[0] == 'User_Type':
                self.service_user_df.at[idx, random_cols[0]] = random.choice(list(self.service_user_df['User_Type'].unique()))
                self.service_user_df.at[idx, 'Changed'] = True
            elif random_cols[0] == 'Email_Address':
                self.service_user_df.at[idx, random_cols[0]] = f"{self.service_user_df.at[idx, 'User_FullName'].split(' ', 1)[0]}.{self.service_user_df.at[idx, 'User_FullName'].split(' ', 1)[1]}@nnuh.nhs.uk"
                # self.service_user_df.at[idx, 'User_FullName'].apply(lambda x: f"{x.split(' ', 1)[0]}.{x.split(' ', 1)[1]}@nnuh.nhs.uk")
                self.service_user_df.at[idx, 'Changed'] = True
        
        return  self.service_user_df[self.service_user_df['Changed'] == True]      
            
    def generate_del_serveUser_data(self, noDelRows):
        randomIndices = np.random.choice(self.service_user_df.index, size=noDelRows, replace=False)

        for i, idx in enumerate(randomIndices):
            self.service_user_df.at[idx, 'DelFlag'] = 'D'
        
        return self.service_user_df.loc[self.service_user_df['DelFlag'] == 'D']

    def merge_user_table(self, insertoutput, updateoutput, delOutput):
        updated_User = pd.concat([insertoutput, updateoutput, delOutput], ignore_index=True)
        updated_User = updated_User.where(pd.notnull(updated_User), ' ')
        return updated_User        

    # def write_to_db(self, merged_df):
    #     cursor = self.db_connector.connection.cursor()
    #     """Write the DataFrame to the database in chunks."""
        
    #     chunk_size = 100

    #     for start in range(0, len(merged_df), chunk_size):
    #         end = start + chunk_size
    #         chunk = merged_df.iloc[start:end]

    #         for rows in chunk.itertuples():
    #             query = """INSERT INTO Stream.ExtractICE_SERVICE_USER(
    #                              User_Index,
    #                              User_FullName,
    #                              Organisation,
    #                              User_Type,
    #                              Clinician_Index,
    #                              Email_Address,
    #                              User_Name,
    #                              Date_Added,
    #                              Changed,
    #                              DelFlag
    #                      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""

    #             values = (
    #                 rows.User_Index,
    #                 rows.User_FullName,
    #                 rows.Organisation,
    #                 rows.User_Type,
    #                 rows.Clinician_Index,
    #                 rows.Email_Address,
    #                 rows.User_Name,
    #                 rows.Date_Added,
    #                 rows.Changed,
    #                 rows.DelFlag
    #             )

    #             cursor.execute(query, values)

    #         self.db_connector.connection.commit()

    #     cursor.close()

    def write_to_db(self, merged_df, chunk_size=100):
        """Write the DataFrame to the database in chunks."""
        cursor = self.db_connector.connection.cursor()
        cursor.fast_executemany = True  # Enables faster bulk inserts in SQL Server

        query = """
            INSERT INTO Stream.ExtractICE_SERVICE_USER (
                User_Index,
                User_FullName,
                Organisation,
                User_Type,
                Clinician_Index,
                Email_Address,
                User_Name,
                Date_Added,
                Changed,
                DelFlag
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        # Helper: Replace None with '' only for text fields
        def clean(value, is_text=False):
            return '' if is_text and value is None else value

        # Fields that are likely to be strings
        text_fields = {
            'User_FullName',
            'Organisation',
            'User_Type',
            'Email_Address',
            'User_Name',
            'Changed'
        }

        # Iterate over DataFrame in chunks
        for start in range(0, len(merged_df), chunk_size):
            end = start + chunk_size
            chunk = merged_df.iloc[start:end]

            values = [
                tuple(
                    clean(getattr(row, col), is_text=(col in text_fields))
                    for col in [
                        'User_Index',
                        'User_FullName',
                        'Organisation',
                        'User_Type',
                        'Clinician_Index',
                        'Email_Address',
                        'User_Name',
                        'Date_Added',
                        'Changed',
                        'DelFlag'
                    ]
                )
                for row in chunk.itertuples(index=False)
            ]

            cursor.executemany(query, values)
            self.db_connector.connection.commit()

        cursor.close()

