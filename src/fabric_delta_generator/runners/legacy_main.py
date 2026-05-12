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
import pandas as pd

server = 'XXXXXx'
database = 'XXyyyy'
connections = DatabaseConnector(server, database)
yesterday = datetime.datetime.now() - datetime.timedelta(days = 2)
noDelRows = 3


# ******************* Import Parameters Table ****************************************

paraQuery = """ SELECT TOP (1000) [TableID]
      ,[TableName]
      ,[Inserts]
      ,[Updates]
      ,[Deletes]
      ,[Comments]
 FROM [ModernDataPlatform].[DataGeneration].[Configuration] 
 WHERE TableName in ('ExtractICE_PATIENT', 'ExtractICE_ICE_CLINICIAN', 'ExtractICE_SERVICE_INVESTIGATIONS', 'ExtractICE_SERVICE_SAMPLES', 'ExtractICE_SERVICE_USER', 'ExtractICE_LOCATION',
                      'ExtractICE_SERVICE_REQUESTS', 'ExtractICE_SERVICE_REPORTS', 'ExtractICE_SERVICE_RESULTS')"""

parameterstbl = connections.sql_to_df(paraQuery)
parameterstbl = pd.DataFrame(parameterstbl)


#*********** 01 PATIENT DELTA*************

# intialise parameters for patients updates and inserts

patient_Query = """SELECT * FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_PATIENT]"""
basepatient_table = connections.sql_to_df(patient_Query)
time_input = yesterday
existing_nhs_numbers = set(basepatient_table['New_NHS_Number'].unique())
noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_PATIENT', 'Updates'].iat[0]
NoNewInserts = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_PATIENT', 'Inserts'].iat[0]
noDelRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_PATIENT', 'Deletes'].iat[0]

parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_PATIENT', 'Updates'].iat[0]
patientupdates = patientUpdates(connections, basepatient_table)

# Generate patient new Patient Insertsrts, updates 
pat_inserts = patientupdates.generatePatientInserts(NoNewInserts, time_input, existing_nhs_numbers, basepatient_table)
pat_modify = patientupdates.modifyPatientBase(noChangedRows)

# Generate deleted records

pat_Del = patientupdates.generate_del_patient_data(noDelRows)

# Merge Updates and Inserts
pat_merge = patientupdates.mergerInsertUpdatePatient(pat_inserts, pat_modify, pat_Del)

# Write to db
patientupdates.write_to_db(pat_merge)

# # ********************** 02 CLINICIAN DELTA **************************************************

# clinician_Query = """SELECT * FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_ICE_CLINICIAN] """

# start_time = yesterday
# noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_ICE_CLINICIAN', 'Updates'].iat[0]
# noNewInserts = 10000 #parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_ICE_CLINICIAN', 'Inserts'].iat[0]
# noDelRows =parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_ICE_CLINICIAN', 'Deletes'].iat[0]

# baseclinician_table = connections.sql_to_df(clinician_Query)

# clinicianClass = clinicianInserts(connections, baseclinician_table, start_time)

# # Generate New clinician inserts data
# insertsClinicianData = clinicianClass.generate_clinician_data(noNewInserts)

# # Generate updated clinician inserts data
# updatedClinicianData = clinicianClass.generate_updated_clinician_data(noChangedRows)

# # Generate Deleted Clinician data
# delClinician = clinicianClass.generate_del_clinician_data(noDelRows)

# # merge inserts with updates
# mergedClinicianData = clinicianClass.merged_clinician_data(insertsClinicianData, updatedClinicianData, delClinician)

# # Write to db
# clinicianClass.write_to_db(mergedClinicianData)


# # #********** 03 SERVICE INVESTIGATIONS DELTA ***************************************************************

# servInvestQuery = """SELECT * FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_INVESTIGATIONS] """
# serveOld_df = connections.sql_to_df(servInvestQuery)

# noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_INVESTIGATIONS', 'Updates'].iat[0]
# noNewInserts = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_INVESTIGATIONS', 'Inserts'].iat[0]
# noDelRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_INVESTIGATIONS', 'Deletes'].iat[0]

# serveInvestDelta = serviceInvestigationsInserts(connections, serveOld_df)

# # Generate new service investigations inserts
# insertserveInvest_df = serveInvestDelta.generate_service_investigations(noNewInserts)

# # Generate updated service investigations inserts
# updatedserveInvest_df = serveInvestDelta.generate_updates_investigations(noChangedRows)

# # Generate Delete records
# delRecords_df = serveInvestDelta.generate_del_servInvest_data(noDelRows)

# # Merge Inserts, Updates and Delete records
# mergedServeInserts_df = serveInvestDelta.merged_update_insert(insertserveInvest_df, updatedserveInvest_df, delRecords_df)

# # Write to db
# serveInvestDelta.write_to_db(mergedServeInserts_df)


# # # #********** 04 SERVICE SAMPLES DELTA ***************************************************************

# servSamplesQuery = """ SELECT [Sample_Index]
#                               ,[Collection_DateTime]
#                               ,[Collection_DateTimeReceived]
#                           FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_SAMPLES]"""

# servSamples_df = connections.sql_to_df(servSamplesQuery)

# noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_SAMPLES', 'Updates'].iat[0]
# noNewInserts = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_SAMPLES', 'Inserts'].iat[0]
# noDelRows =parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_SAMPLES', 'Deletes'].iat[0]

# interval = 40   #represent input intervals
# max_seconds = 100 #max interval in seconds
# start_time = yesterday


# servicesamplesClass = ServiceSamples(connections, servSamples_df, start_time, interval, max_seconds)

# Generate new service samples
# newInsertsServSamples = servicesamplesClass.insert_service_sample_df(noNewInserts)

# #generate update serve sample data
# newUpdatedServSamples = servicesamplesClass.update_service_sample_df(noChangedRows)

# # Generate delete service samples
# delServeSamples = servicesamplesClass.del_service_sample(noDelRows)

# # Merge the update, insert and deleted data
# mergedServeSamples = servicesamplesClass.merged_service_samples(newInsertsServSamples, newUpdatedServSamples, delServeSamples)

# # Write to db
# servicesamplesClass.write_to_db(mergedServeSamples)

# # #********** 05 SERVICE USER DELTA ***************************************************************

# servUserQuery = """ SELECT * FROM DATAGENERATION.ExtractICE_SERVICE_USER"""

# service_user_df = connections.sql_to_df(servUserQuery)
# ice_clinician_df = baseclinician_table

# noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_USER', 'Updates'].iat[0]
# noNewInserts = 74233 #parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_USER', 'Inserts'].iat[0]
# noDelRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_USER', 'Deletes'].iat[0]

# serviceUserClass = UserService(connections, noNewInserts, service_user_df, ice_clinician_df, start_time)

# Generate new user inserts
# servUserInserts = serviceUserClass.generate_user_dataframe()

# # Generate updates for service user
# updateUsers_df = serviceUserClass.generate_user_update(noChangedRows)

# # Generate deleted data for service users
# delServUsers_df = serviceUserClass.generate_del_serveUser_data(noDelRows)

# # Generate the merged data
# merged_df = serviceUserClass.merge_user_table(servUserInserts, updateUsers_df, delServUsers_df)
# # print(merged_df)

# # Write to db
# serviceUserClass.write_to_db(merged_df)

# # # #********** 06 LOCATION DELTA ***************************************************************

# locationQuery = """SELECT [Location_Index]
#                         ,[Location_Specialty]
#                         ,[Clinic_purpose]
#                         ,[Location_Nat_Code]
#                         ,[Master_Record]
#                         ,[Location_active]
#                         ,[Organisation_Code]
#                         ,[Contact_Name]
#                         ,[Master_Location_Index]
#                         ,[Clinic_Name]
#                         ,[RecordDateTime]
#               FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_LOCATION]"""

# service_user_df = service_user_df

# start_time = yesterday

# noNewInserts = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_LOCATION', 'Inserts'].iat[0]
# noDelRows =parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_LOCATION', 'Deletes'].iat[0]

# loctable = connections.sql_to_df(locationQuery)

# locationClass = LocationDelta(noNewInserts, service_user_df, connections, loctable)

# # Generate new location inserts
# insertLocationdf = locationClass.generate_insert_location_df(noNewInserts, start_time)

# # Generate location delete data:
# delLocationdf = locationClass.generate_del_location_data(noDelRows)

# # Generate Merged Location data
# mergedLocDf = locationClass.merged_location_data(insertLocationdf, delLocationdf)

# # Write to db
# locationClass.write_to_db(mergedLocDf)


# # #********** 07 SERVICE REQUEST DELTA ***************************************************************
# icedatabase = 'Extract_ICE'
# pat_connections = DatabaseConnector(server, icedatabase)
# patientIdentifyQuery = """  SELECT TOP (500000)* 
#   FROM [Extract_ICE].[dbo].[ICEPatientIdentifiers]"""

# patientIdentify_df = pat_connections.sql_to_df(patientIdentifyQuery)

# servRequestQuery = """SELECT [Service_Request_Index]
#                             ,[Service_Provider_ID]
#                             ,[Request_Type]
#                             ,[Location_Index]
#                             ,[Status]
#                             ,[Request_ID]
#                             ,[Clinician_Index]
#                             ,[PatientID]
#                             ,[Hospital_Number]
#                             ,[Requested_By]
#                             ,[DateTime_Of_Request]
#                             ,[DateTime_Received]
#                         FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_REQUESTS]
#                           """

# service_requests_df = connections.sql_to_df(servRequestQuery)
# ice_location_df = loctable
# patient_df = basepatient_table
# ice_patient_identifiers_df = patientIdentify_df

# noNewInserts = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_REQUESTS', 'Inserts'].iat[0]
# noDelRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_REQUESTS', 'Deletes'].iat[0]

# servRequestClass = ServiceRequestGenerator(noNewInserts, service_requests_df, baseclinician_table, ice_location_df, patient_df, ice_patient_identifiers_df, connections)

# # Generate new service request inserts
# servRequestInsert = servRequestClass.generate_service_request_df()

# # Generate del serve request
# delServReq = servRequestClass.generate_del_servRequest_df(noDelRows)

# # Generate Merged Inserts and del data
# merged_serveReq = servRequestClass.merge_servReq_df(servRequestInsert, delServReq)

# # Write to db
# servRequestClass.write_to_db(merged_serveReq)


# # # # #********** 08 SERVICE REPORTS DELTA ***************************************************************
# servReportQuery = """SELECT [Service_Report_Index]
#                     ,[Status]
#                     ,[Category]
#                     ,[Service_Report_Type]
#                     ,[Filed]
#                     ,[Service_Request_Index]
#                     ,[Date_Added]
#                     ,[Location_IDX]
#                     ,[DateTime_of_Report]
#                 FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_REPORTS]
#                           """

# serveReport_df = connections.sql_to_df(servReportQuery)

# service_investigations_df = serveOld_df
# service_req_df = service_requests_df
# service_reportbase = serveReport_df

# noChangedRows =  parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_REPORTS', 'Updates'].iat[0]
# noDelRows =parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_REPORTS', 'Deletes'].iat[0]

# servReportClass = ServiceReportDelta(service_investigations_df, service_req_df, service_reportbase, connections)

# # Generate new inserts serve reports
# InsertservReport = servReportClass.generate_service_reports_df()

# # generate updated serve reports
# updatedServReports = servReportClass.generate_updates_service_reports(noChangedRows)

# # Generate delete serve Reports
# delServReports = servReportClass.generate_del_service_reports(noDelRows)

# # Generate merged data serve Reports
# mergedServReports = servReportClass.merged_service_reports(InsertservReport, updatedServReports, delServReports)

# # Write to db
# servReportClass.write_to_db(mergedServReports)


# # # #********** 09 SERVICE RESULT DELTA ***************************************************************
# serveResultQuery = """
#                       SELECT * FROM [ModernDataPlatform].[DataGeneration].[ExtractICE_SERVICE_RESULTS]"""

# service_report_index = serveReport_df
# BaseServResult_df =  connections.sql_to_df(serveResultQuery)
# Service_Investigations_df = serveOld_df
# Service_Sample_df = servSamples_df
# service_report_index = service_report_index
# noChangedRows = parameterstbl.loc[parameterstbl['TableName'] == 'ExtractICE_SERVICE_RESULTS', 'Updates'].iat[0]

# serveResultClass = ServiceResultGenerator(BaseServResult_df, Service_Investigations_df, Service_Sample_df, connections)

# # Generate new inserts results data
# serveResultInserts = serveResultClass.generate_service_results()

# # Generate updated results data
# serveResultupdates = serveResultClass.generate_update_servResults(noChangedRows)

# # Generate merged results data
# mergedServeResults = serveResultClass.merged_servResults(serveResultInserts, serveResultupdates)

# # Write to db
# serveResultClass.write_to_db(mergedServeResults)