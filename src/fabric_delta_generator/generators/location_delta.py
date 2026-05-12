import pandas as pd
import random
from faker import Faker
import pyodbc
import numpy as np
from fabric_delta_generator.core.timediff import Timediff

class LocationDelta:
    def __init__(self, unit, service_user_df, db_connector, baseLocation):
        self.unit = unit
        self.service_user_df = service_user_df
        self.fake = Faker('en_GB')
        self.db_connector = db_connector
        self.baseLocation = baseLocation
        #Faker.seed(seed_fake)
        self.user_type_weights = service_user_df['User_Type'].value_counts()
        #Faker.seed(seed_user_type)
        self.connection = None  # Initialize connection as None

    # def connect_to_db(self, server, database):
    #     """Establish a database connection."""
    #     connection_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;'
    #     self.connection = pyodbc.connect(connection_str)

    def generate_insert_location_df(self, num_units, start_time):
        loc_index_start = self.baseLocation['Location_Index'].max() + 1

        loc_spec_weights = list(self.baseLocation['Location_Specialty'].value_counts())
        clinic_purpose_weights = list(self.baseLocation['Clinic_purpose'].value_counts(dropna=False))
        loc_nat_code_weights = list(self.baseLocation['Location_Nat_Code'].value_counts(dropna=False))

        clinic_names_pre = ['Medical', 'Medical services', 'GP', 'Surgery', 'Ward', 'Dept', 'Medical Center', 'Hosp', 'Unit']
        clinic_names_weights = [9, 10, 12, 10, 10, 8, 12, 14, 11]

        location_specialties = self.baseLocation['Location_Specialty'].unique()
        clinic_purposes = self.baseLocation['Clinic_purpose'].unique()
        location_nat_codes = self.baseLocation['Location_Nat_Code'].unique()

        data = {
            'Location_Specialty': [random.choices(location_specialties, weights=loc_spec_weights, k=1)[0] for _ in range(num_units)],
            'Clinic_purpose': [random.choices(clinic_purposes, weights=clinic_purpose_weights, k=1)[0] for _ in range(num_units)],
            'Location_Nat_Code': [random.choices(location_nat_codes, weights=loc_nat_code_weights, k=1)[0] for _ in range(num_units)],
            'Master_Record': [self.fake.boolean(chance_of_getting_true=94) for _ in range(num_units)],
            'Location_active': [self.fake.boolean(chance_of_getting_true=5) for _ in range(num_units)],
            'Organisation_Code': ['RM100' for _ in range(num_units)],
            'Contact_Name': ['None' for _ in range(num_units)]
        }

        ice_location_df = pd.DataFrame(data)
        ice_location_df.index = range(loc_index_start, loc_index_start + num_units)
        ice_location_df.index.name = 'Location_Index'
        ice_location_df = ice_location_df.reset_index()
        ice_location_df['Master_Location_Index'] = ice_location_df['Location_Index']

        ice_location_df.loc[ice_location_df['Location_Nat_Code'] != 'None', 'Clinic_Name'] = ice_location_df['Location_Nat_Code']
        ice_location_df['Clinic_purpose'] = ice_location_df['Clinic_purpose'].replace({np.nan: None})

        ice_location_df['Clinic_Name'] = ice_location_df['Clinic_Name'].astype(str)
        ice_location_df.loc[ice_location_df['Clinic_Name'] == 'None', 'Clinic_Name'] = (
            ice_location_df['Clinic_Name'].apply(lambda x: self.fake.street_name() if x == 'None' else x) + 
            ' ' + random.choices(clinic_names_pre, weights=clinic_names_weights, k=1)[0]
        )

        time_diff = Timediff(start_time)
        time_list = time_diff.generate_time_list(len(ice_location_df))
        ice_location_df['RecordDateTime'] = time_list

        return ice_location_df

    def generate_del_location_data(self, noDelRows):
        randomIndices = np.random.choice(self.baseLocation.index, size=noDelRows, replace=False)

        for _, idx in enumerate(randomIndices):
            self.baseLocation.at[idx, 'DelFlag'] = 'D'
        
        return self.baseLocation.loc[self.baseLocation['DelFlag'] == 'D']


    def merged_location_data(self, insertedLocation, delLocation):
        mergedLocation_df = pd.concat([insertedLocation, delLocation], ignore_index=True)
        mergedLocation_df = mergedLocation_df.where(pd.notnull(mergedLocation_df), ' ')

        return mergedLocation_df

    def write_to_db(self, new_insert_loc_df, chunk_size=100):
        """Write the DataFrame to the database in chunks."""
        
        cursor = self.db_connector.connection.cursor()

        for start in range(0, len(new_insert_loc_df), chunk_size):
            end = start + chunk_size
            chunk = new_insert_loc_df.iloc[start:end]
            
            for row in chunk.itertuples(index=False):
                query = """INSERT INTO Stream.ExtractICE_LOCATION (
                                Location_Index,
                                Location_Specialty,
                                Clinic_purpose,
                                Location_Nat_Code,
                                Master_Record,
                                Location_active,
                                Organisation_Code,
                                Contact_Name,
                                Master_Location_Index,
                                Clinic_Name,
                                RecordDateTime,
                                DelFlag
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""" 
                
                values = (
                    row.Location_Index,
                    row.Location_Specialty,
                    row.Clinic_purpose,
                    row.Location_Nat_Code,
                    row.Master_Record,
                    row.Location_active,
                    row.Organisation_Code,
                    row.Contact_Name,
                    row.Master_Location_Index,
                    row.Clinic_Name,
                    row.RecordDateTime,
                    row.DelFlag
                )

                values = tuple(value if value is not None else '' for value in values)

                cursor.execute(query, values)

            self.db_connector.connection.commit()

        cursor.close()
