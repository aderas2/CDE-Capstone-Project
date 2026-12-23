
from Ingestion_Task.Data_Source_Connectors.google import (
    get_drive_service,
)

FOLDER_ID = "1dc3FbxkOybgJBFC2vjujCFjZPaqiPiYf"

drive_service = get_drive_service()

# Test access to the shared folder
folder = drive_service.files().get(
    fileId=FOLDER_ID,
    fields="id, name, mimeType",
).execute()

print("\nGoogle Drive folder access successful!")
print("Folder name:", folder["name"])



# List files directly inside the shared folder
response = drive_service.files().list(
    q=f"'{FOLDER_ID}' in parents and trashed=false",
    fields="nextPageToken, files(id, name, mimeType, parents)",
    pageSize=100,
    supportsAllDrives=True,
    includeItemsFromAllDrives=True,
).execute()

files = response.get("files", [])

print(f"\nTotal files found: {len(files)}")

for file in files:
    print(
        f"Name: {file['name']} | "
        f"Type: {file['mimeType']} | "
        f"ID: {file['id']}"
    )
