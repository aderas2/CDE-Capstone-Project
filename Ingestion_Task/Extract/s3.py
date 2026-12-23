
from Ingestion_Task.Data_Source_Connectors.s3 import list_s3_objects

datasets = [
    "cdebite/app_events/",
    "cdebite/driver_gps_pings/"
]

for dataset in datasets:

    objects = list_s3_objects(dataset)

    print(f"{dataset}: {len(objects)} files")
