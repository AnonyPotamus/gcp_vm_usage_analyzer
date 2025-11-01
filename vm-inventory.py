"""
GCP VM Inventory Script

This script analyzes VM usage across all projects in a GCP organization,
including projects in folders and subfolders.

Dependencies:
- google-auth
- google-auth-oauthlib
- google-auth-httplib2
- google-api-python-client
- openpyxl

Installation:
Before running this script, ensure you have Python 3.6+ installed, then run:
pip install --upgrade google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client openpyxl

Credentials Setup:
1. Go to the Google Cloud Console (https://console.cloud.google.com/).
2. Navigate to "APIs & Services" > "Credentials".
3. Click "Create Credentials" > "OAuth client ID".
4. Choose "Desktop app" as the application type.
5. Download the client configuration and save it as 'credentials.json' in the same directory as this script.

Usage:
1. Ensure you have the 'credentials.json' file in the same directory as this script.
2. Verify that the organization_id in the main() function is correct.
3. Run the script: python script_name.py

Note: This script requires appropriate permissions to list projects, folders, and access VM data across your organization.
"""

import os
import sys
import logging
import warnings
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from openpyxl import Workbook

# Suppress warnings about file_cache
warnings.filterwarnings("ignore", message="file_cache is unavailable when using oauth2client >= 4.0.0")

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/cloud-platform']

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_credentials():
    logging.info("Starting authentication process")
    creds = None
    if os.path.exists('token.json'):
        logging.info("Found existing token.json file")
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logging.info("Refreshing expired credentials")
            creds.refresh(Request())
        else:
            logging.info("Initiating new authentication flow")
            if not os.path.exists('credentials.json'):
                logging.error("credentials.json file not found. Please follow the Credentials Setup instructions in the script's docstring.")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        logging.info("Saving credentials to token.json")
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    logging.info("Authentication process completed")
    return creds

def get_all_projects(resource_manager_v1, resource_manager_v2, parent):
    logging.info(f"Retrieving projects and folders for parent: {parent}")
    projects = []
    folders = []

    try:
        # List projects in the current parent (organization or folder)
        request = resource_manager_v1.projects().list(filter=f"parent.id={parent.split('/')[-1]}")
        while request is not None:
            response = request.execute()
            for project in response.get('projects', []):
                logging.info(f"Found project: {project['projectId']}")
                projects.append(project['projectId'])
            request = resource_manager_v1.projects().list_next(previous_request=request, previous_response=response)

        # List folders in the current parent
        request = resource_manager_v2.folders().list(parent=parent)
        while request is not None:
            response = request.execute()
            for folder in response.get('folders', []):
                logging.info(f"Found folder: {folder['name']}")
                folders.append(folder['name'])
            request = resource_manager_v2.folders().list_next(previous_request=request, previous_response=response)

        # Recursively get projects from subfolders
        for folder in folders:
            projects.extend(get_all_projects(resource_manager_v1, resource_manager_v2, folder))

        logging.info(f"Total projects found in {parent}: {len(projects)}")
        return projects
    except HttpError as e:
        logging.error(f"Error retrieving projects and folders: {e}")
        if e.resp.status == 403:
            logging.error("This might be due to insufficient permissions. Please check your account's roles.")
        return []

def get_vm_data(compute_service, project_id):
    logging.info(f"Retrieving VM data for project: {project_id}")
    vm_data = []
    try:
        request = compute_service.instances().aggregatedList(project=project_id)
        while request is not None:
            response = request.execute()
            for zone, instances_data in response['items'].items():
                if 'instances' in instances_data:
                    for instance in instances_data['instances']:
                        machine_type = instance['machineType'].split('/')[-1]
                        region = '-'.join(zone.split('-')[:2])
                        vm_name = instance['name']
                        vm_data.append({
                            'project_id': project_id,
                            'region': region,
                            'machine_type': machine_type,
                            'name': vm_name
                        })
                        logging.info(f"Found VM in {project_id}: {vm_name} ({machine_type}) in {region}")
            request = compute_service.instances().aggregatedList_next(previous_request=request, previous_response=response)
    except HttpError as e:
        logging.error(f"Error getting VM data for project {project_id}: {e}")
    logging.info(f"VM data retrieval completed for project: {project_id}")
    return vm_data

def main():
    logging.info("Starting GCP VM Inventory Script")
    try:
        creds = get_credentials()
    except Exception as e:
        logging.error(f"Error during authentication: {str(e)}")
        logging.error("Please ensure you have followed the Credentials Setup instructions in the script's docstring.")
        sys.exit(1)
    
    logging.info("Building Google Cloud services")
    try:
        resource_manager_v1 = build('cloudresourcemanager', 'v1', credentials=creds)
        resource_manager_v2 = build('cloudresourcemanager', 'v2', credentials=creds)
        compute = build('compute', 'v1', credentials=creds)
    except Exception as e:
        logging.error(f"Error building Google Cloud services: {str(e)}")
        sys.exit(1)
    
    organization_id = 'XXXXXXXX'  # Your organization ID
    
    projects = get_all_projects(resource_manager_v1, resource_manager_v2, f'organizations/{organization_id}')
    if not projects:
        logging.error("No projects found or error occurred while retrieving projects.")
        sys.exit(1)
    
    logging.info("Creating Excel workbook")
    wb = Workbook()
    ws = wb.active
    ws.append(['Project ID', 'Region', 'Machine Type', 'VM Name'])
    
    logging.info("Processing projects and retrieving data")
    for project_id in projects:
        logging.info(f"Processing project: {project_id}")
        vm_data = get_vm_data(compute, project_id)
        
        if vm_data:
            for vm in vm_data:
                ws.append([vm['project_id'], vm['region'], vm['machine_type'], vm['name']])
                logging.info(f"Added data: Project {vm['project_id']}, Region {vm['region']}, Machine Type {vm['machine_type']}, VM Name {vm['name']}")
        else:
            ws.append([project_id, 'N/A', 'N/A', 'No VMs'])
            logging.info(f"Added data: Project {project_id}, No VMs")
    
    logging.info("Saving Excel file")
    wb.save('gcp_vm_inventory.xlsx')
    logging.info("Script execution completed")

if __name__ == '__main__':
    main()