A comprehensive Python script that generates an inventory of all virtual machines (VMs) across your entire Google Cloud Platform organization. This tool scans all projects within the organization, including those nested in folders and subfolders, to provide a complete view of your VM resources.
Features

Recursively scans the entire GCP organization hierarchy
Discovers all projects, including those nested in folders and subfolders
Collects detailed information about each VM:

Project ID
Region
Machine Type
VM Name


Exports results to an easy-to-analyze Excel spreadsheet
Provides detailed logging for monitoring progress and troubleshooting

Prerequisites

Python 3.6 or later
Google Cloud SDK installed and configured
Required Python packages:
google-auth
google-auth-oauthlib
google-auth-httplib2
google-api-python-client
openpyxl


Installation

Install the required Python packages:
bashpip install --upgrade google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client openpyxl

Create OAuth credentials:

Go to the Google Cloud Console (https://console.cloud.google.com/)
Navigate to "APIs & Services" > "Credentials"
Click "Create Credentials" > "OAuth client ID"
Choose "Desktop app" as the application type
Download the client configuration and save it as credentials.json in the same directory as the script



Required Permissions
The user or service account running this script needs the following permissions at the organization level:

resourcemanager.projects.get
resourcemanager.projects.list
resourcemanager.folders.get
resourcemanager.folders.list
compute.instances.list

These can be granted through roles like:

Resource Manager Viewer
Compute Viewer

Usage

Ensure you have the credentials.json file in the same directory as the script
Modify the organization_id in the main() function to match your organization ID:
pythonorganization_id = '806199614653'  # Replace with your organization ID

Run the script:
bashpython vm_inventory.py


Authentication Flow
The script uses OAuth 2.0 for authentication:

On first run, it will open a browser window for you to authenticate
After successful authentication, a token.json file will be generated
Subsequent runs will use the token until it expires
If the token expires, the script will refresh it or initiate a new authentication flow

Output
The script generates an Excel file named gcp_vm_inventory.xlsx containing:

One row per VM with project, region, machine type, and name
Projects with no VMs are included with "No VMs" indicator
Results are organized in a table format for easy filtering and sorting

Troubleshooting
Authentication Issues

Ensure your credentials.json file is correctly downloaded from the Google Cloud Console
If you see an error about invalid credentials, delete the token.json file and run the script again

Permission Issues

If you see "403 Forbidden" errors, check that your account has the necessary permissions
For organization-wide scans, you need permissions at the organization level

API Limitations

For large organizations, the script may take a significant amount of time to run
The script might hit API quotas for very large organizations

Known Limitations

The script currently only collects basic VM information. It does not include details like disk size, network configuration, or installed software
The script does not capture stopped or terminated instances that may exist in the projects
Processing time increases with the number of projects and VMs in the organization