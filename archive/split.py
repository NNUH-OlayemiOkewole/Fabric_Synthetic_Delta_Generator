from patientsUpdate import patientUpdates 
from clinicianDelta import clinicianInserts
#import DeltaGenerator.clinicianDelta as clinicianDelta
from serviceInvestigationsDelta import serviceInvestigationsInserts
import datetime
from sqlConnector import DatabaseConnector
from locationDelta import LocationDelta
from serviceSamples import ServiceSamples
from serviceUserDelta import UserService
from serviceRequestDelta import ServiceRequestGenerator
from serviceReportDelta import ServiceReportDelta
from serviceResultDelta import ServiceResultGenerator

server = 'XXXXXX'
database = 'ModernDataPlatform'
connections = DatabaseConnector(server, database)
yesterday = datetime.datetime.now() - datetime.timedelta(days = 1)

from timediff import Timediff
import datetime
import pandas as pd
import numpy as np, random

unit = 10
interval = 60   #represent input intervals
max_seconds = 300 #max interval in seconds
start_time = datetime.datetime.now() - datetime.timedelta(days = 1)

noChangedRows = 20

# timediff = Timediff(start_time, interval, max_seconds)
# time_list = timediff.generate_time_list(unit)
# print(time_list)

# valt = pd.to_datetime(time_list)

# sample1 = np.array(np.random.choice(pd.to_datetime(time_list), size=1))[0] #+ 
# # valtime = pd.to_timedelta([datetime.timedelta(seconds=random.randint(0, max_seconds))])

# # print(pd.to_datetime(sample1 + valtime))
# print(valt)
# print(sample1)
# # print(valtime)

# import time
# servSamplesQuery = """ SELECT [Sample_Index]
#                               ,[Collection_DateTime]
#                               ,[Collection_DateTimeReceived]
#                           FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_SAMPLES]"""
# servSamples_df = connections.sql_to_df(servSamplesQuery)
# base_df = servSamples_df

# random_indices = np.random.choice(base_df.index, size=noChangedRows, replace=False)
# timediff = Timediff(start_time, interval, max_seconds)
# time_list = timediff.generate_time_list(noChangedRows)
# time_list = pd.to_datetime(time_list)

# for i, idx in enumerate(random_indices):
#                 base_df.at[idx, 'Collection_DateTime'] = time_list[i]
#                 base_df.at[idx, 'Changed'] = True
#                 #print(time_list[i])
#                 random_seconds = random.randint(0, max_seconds)
#                 delta = pd.to_timedelta(random_seconds, unit='s')
#                 base_df.at[idx, 'Collection_DateTimeReceived'] = base_df.at[idx, 'Collection_DateTime'] + delta


# print(base_df.loc[base_df['Changed'] == True])



timediff = Timediff(datetime.datetime.today() - datetime.timedelta(days=1))
time_list = timediff.generate_time_list(1)[0]


print(time_list)