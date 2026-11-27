
README for Automatic Network Generation Application
--------------------------------------------------------------------------------------
Introduction
This application is a FastAPI-based service for processing and analyzing cell line data, integrating with various data sources like GDSC (Genomics of Drug Sensitivity in Cancer), PanDrugs, TTD (Therapeutic Target Database), and DrugBank. The application provides endpoints to upload and update data files, process them, and extract unique nodes from cell lines based on cancer type and Z-score filtering.

Table of Contents
-----------------------------------------------------------------------------------------
Application Structure
Dependencies
Getting Started
File Descriptions
1. main.py
2. nodes_from_cell_lines/routes.py
3. nodes_from_cell_lines/services
4. nodes_from_cell_lines/schemas
5. nodes_from_cell_lines/services
6. utils.py
7. file_paths.py
Detailed Flow of the Application
Endpoints Description
Error Handling
Conclusion


Application Structure
-----------------------------------------------------------------------------------
The application follows a modular structure with the following main components:

main.py: The entry point of the application, which initializes the FastAPI app and includes routers for different modules.
nodes_from_cell_lines/routes.py: Contains API endpoints related to cell line data processing.
nodes_from_cell_lines/services: Contains business logic for data processing, file handling, and integration with external data sources like PanDrugs, TTD, and DrugBank.
nodes_from_cell_lines/schemas: Defines Pydantic models for input validation.
utils.py: Utility functions for file handling, data cleaning, and response formatting.
file_paths.py: Contains predefined file paths for various input and output files used in the application.
Dependencies
fastapi
uvicorn
pandas
numpy
openpyxl
requests
concurrent.futures
Ensure all dependencies are installed using the following command:


pip install -r requirements.txt

Getting Started
----------------------------------------------------------------------------------------
1. Clone the repository and navigate to the project directory.

2. Ensure all dependencies are installed.

3. Run the application using the command:


uvicorn main:app --reload
The application will be accessible at http://localhost:8000.

File Descriptions
--------------------------------------------------------------------------------------------
1. main.py
This is the entry point of the application. It initializes the FastAPI app and includes the router for the nodes_from_cell_lines module.

Functions and Usage:

app.include_router(node_from_cell_lines_router): Includes the router for cell line nodes extraction.
@app.get("/"): A simple root endpoint that returns a welcome message.

2. nodes_from_cell_lines/routes.py
Contains API endpoints for processing cell line data, updating data files, and extracting nodes from cell lines.

Key Endpoints:

/cell_line_nodes/get_nodes_from_cell_lines/: Accepts a Pydantic model CancerZScoreRequest containing cancer_type, z_score, and a flag response_as_csv_file to determine the response format.
/cell_line_nodes/Update_GDSC_and_Cancer_mapping_files/: Updates GDSC and cancer mapping files based on uploaded files.
/cell_line_nodes/Update_pandrugs/: Processes GDSC data with PanDrugs targets.
/cell_line_nodes/Upload-ttd-file/: Uploads and processes a TTD file to update GDSC data.
/cell_line_nodes/Update-drugbank-files/: Uploads multiple DrugBank files and updates GDSC data with DrugBank targets.
3. nodes_from_cell_lines/services
This directory contains the core business logic for processing GDSC data and integrating with external data sources.

3.1. Update_GDSC_and_Drug_Files.py
Functions:

process_gdsc_and_drug_files(): Main function for processing GDSC datasets, cell line data, and drug information. It performs the following steps:
Reads and cleans GDSC1, GDSC2, and GDSC Cell Lines files as pandas dataframes.
Concatenates GDSC1 and GDSC2 into a unified DataFrame.
Adds tissue type and sub-tissue types from the GDSC cell line file.
Adds cancer type from a manually created cancer type file.
Saves the processed GDSC data to a CSV file.
Processes the 'DRUG_NAME' column from the processed GDSC data to clean and normalize drug names.

3.2. Update_PanDrugs_Data.py
Functions:
process_gdsc_with_pandrugs(): Wrapper function that orchestrates the processing of GDSC data with PanDrugs targets.

3.3. Update_TTD_Data.py
Functions:
process_ttd_and_update_gdsc(): Wrapper function to process the TTD file and update the GDSC data with TTD targets.

3.4. Update_DrugBank_Data.py
Functions:
process_drugbank_and_update_gdsc(): Wrapper function to process DrugBank files, map drug targets, and update GDSC data.

3.5. Merging_Cell_Lines_Tissue_Type_Data.py
Functions:
map_with_tissue_types(): Merges GDSC data with tissue types based on cell line names.

3.6. Mapping_Cancer_Type.py
Functions:
map_cancer_types(): Maps tissue sub-types to cancer types using a predefined mapping file.

3.7. processing_drug_names.py
Functions:
process_drug_names(): Processes drug names by cleaning and normalizing them for consistency.

4. nodes_from_cell_lines/schemas
Contains the Pydantic models used for request validation.

Key Models:
CancerZScoreRequest: Defines the structure for the /get_nodes_from_cell_lines/ endpoint request. It contains:
cancer_type: The type of cancer to filter by.
z_score: The z-score threshold to filter by.
response_as_csv_file: Boolean flag to determine the response format (CSV or JSON).

5. utils.py
Contains utility functions for file handling, data cleaning, and response formatting.

Key Functions:
clean_dataframe_spaces(): Cleans a pandas DataFrame by stripping leading and trailing spaces from all string columns.
read_and_clean_csv(): Reads a CSV file and cleans it by removing leading/trailing spaces in column names and cell values.
read_and_clean_xlsx(): Reads an Excel file and cleans it similarly to the CSV reader.
save_file(): Saves an uploaded file to the specified path.
save_dataframe_to_csv(): Saves a DataFrame to a specified CSV file path.
check_files_exist(): Checks if the required files exist before proceeding with processing.
check_files_uploaded(): Validates that at least one file has been uploaded in an endpoint request.
create_zip_response(): Creates a ZIP file from multiple CSV files and returns it as a FastAPI StreamingResponse.
dataframe_to_csv_response(): Converts a DataFrame to a downloadable CSV file response for FastAPI.
dataframe_to_json_response(): Converts a DataFrame to a JSON response for FastAPI.

6. file_paths.py
Contains predefined paths for various input and output files used in the application.
Example Paths:
gdsc1: Path to GDSC1 data file.
gdsc2: Path to GDSC2 data file.
cell_lines_file: Path to GDSC Cell Line file.
cancer_mapping: Path to Cancer Types mapping file.
processed_gdsc_data: Path to the processed GDSC data file.
processed_drugs_data: Path to the processed drugs data file.

Detailed Flow of the Application
---------------------------------------------------------------------------------------------------
1. Data Upload and Processing:
The user uploads various data files (GDSC, PanDrugs, TTD, DrugBank) through different endpoints.
The uploaded files are saved to predefined paths, and the data is processed using business logic defined in the services module.

2.GDSC and Drug Data Processing:
GDSC data is processed by reading GDSC1 and GDSC2 data, merging with tissue type and cancer type information, and cleaning drug names.
The processed data is saved as CSV files for further use.

3.Integration with External Data Sources:
Data from PanDrugs, TTD, and DrugBank are integrated with GDSC data to enrich the information with additional drug targets and mappings.

4.Node Extraction:
The /get_nodes_from_cell_lines/ endpoint allows the user to extract unique nodes from cell lines based on cancer type and Z-score filtering.
The results can be returned as a JSON response or downloadable CSV files.

Endpoints Description

/get_nodes_from_cell_lines/
Method: POST
Request Body:
json
{
  "cancer_type": "Lung Cancer",
  "z_score": -2.0,
  "response_as_csv_file": true
}
Description: Extracts unique nodes from cell lines based on cancer type and Z-score filtering.
Response:
JSON: Returns the filtered data and extracted nodes as a JSON object.
CSV: Returns the data as zipped CSV files.

/Update_GDSC_and_Cancer_mapping_files/
Method: POST
Request Body: Upload multiple files.
Description: Updates GDSC and cancer mapping files.
Response: A message indicating the successful update of files.

/Update_pandrugs/
Method: POST
Description: Processes the GDSC data with PanDrugs targets.
Response: A message indicating successful processing.

/Update-ttd-file/
Method: POST
Request Body: Upload a TTD file.
Description: Uploads and processes a TTD file to update GDSC data.
Response: A message indicating successful processing.

/Update-drugbank-files/
Method: POST
Request Body: Upload multiple DrugBank files.
Description: Updates GDSC data with DrugBank targets.
Response: A message indicating successful processing.

Error Handling
The application uses FastAPI's built-in exception handling mechanism to return appropriate error messages and status codes for different scenarios:
400 Bad Request: Raised when required files are not uploaded or invalid file types/sizes are detected.
404 Not Found: Raised when required files are missing for processing.
500 Internal Server Error: Raised for any unexpected errors during processing or file handling.
Conclusion
This application provides a robust and modular approach to processing and analyzing cell line data, integrating with external data sources, and providing detailed insights through unique node extraction. Each component is designed to be reusable and extendable, making it suitable for a variety of data processing tasks in the bioinformatics domain.

