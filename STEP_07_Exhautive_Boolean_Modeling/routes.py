from io import BytesIO
from zipfile import ZipFile
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
import pandas as pd
import json
from datetime import datetime

from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum


# Custom JSON encoder to handle datetime objects
class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


from STEP_01_nodes_from_GDC_DEGs.services.enums import GDC_SampleTypes
from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_EM_method.em_boolean_modeling import  rules_with_EM_method
from STEP_07_Exhautive_Boolean_Modeling.services.generate_network.netowrk_obj_generator import get_network_object

from STEP_07_Exhautive_Boolean_Modeling.services.rules_with_truth_table_method.truth_table_rules import rules_with_truth_tables
from enums import CancerTypeEnum
from utils import create_csv_zip_response



router = APIRouter(
    prefix="/Exhaustive_Boolean_Modeling",
    tags=["Exhaustive_Boolean_Modeling"],
)


@router.post("/boolean_modeling_EM/", response_class=FileResponse)
async def boolean_modeling_EM(
    cancer_type: CancerTypeEnum,
    project_id: str,
    mapped_edges_file: UploadFile, 
    response_as_files: bool = False
):
    try:
        """
        Exhaustive Boolean Modeling with EM Method
        """
        #print the function name
        print("[Exhaustive Boolean Modeling with EM Method - API Endpoint]")
            #convet files to pandas dataframe
        mapped_edges_df = pd.read_csv(mapped_edges_file.file)

        network_object = get_network_object(mapped_edges_df, boolean_modelling_method=BooleanModelingMethodEnum.EM, req_interaction_types=["Inhibits", "Activates"])

        network_obj = await rules_with_EM_method(cancer_type=cancer_type, project_id=project_id, network_obj=network_object)

        if response_as_files:

            Network_Object_json = network_obj.to_dict()
            TISON_rules_txt = network_obj.to_TISON_rules_txt()
            cytoscape_dataframe = network_obj.to_cytoscape_dataframe()

            # Return zipped txt files
            zip_file = BytesIO()
            with ZipFile(zip_file, "w") as zip_obj:
                zip_obj.writestr("Network_Object.json", json.dumps(Network_Object_json, cls=DateTimeEncoder))
                zip_obj.writestr("TISON_Rules.txt", TISON_rules_txt)
                zip_obj.writestr("Cytoscape.csv", cytoscape_dataframe.to_csv(index=False))

            zip_file.seek(0)

            return StreamingResponse(zip_file, media_type="application/zip", headers=   {
                "Content-Disposition": "attachment; filename=Boolean_Modeling_With_EM_Method.zip"
            })

        # Return JSON response
        return {
            "Network_Object": network_obj.to_dict(),
            "TISON_Rules": network_obj.to_TISON_rules_txt(),
            "Cytoscape": cytoscape_dataframe.to_dict(orient="records")
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/boolean_modeling_truth_table/", response_class=FileResponse)
async def truth_table_boolean_modeling(
    cancer_type: CancerTypeEnum, 
    project_id: str,
    mapped_edges_file: UploadFile, 
    response_as_files: bool = False
):
    """
    Rules with Truth Table Method
    """
    try:
        #print the function name
        print("\n[Boolean Modeling with Truth Table - API Endpoint]")
        #convet files to pandas dataframe
        mapped_edges_df = pd.read_csv(mapped_edges_file.file)

        network_object = get_network_object(mapped_edges_df, boolean_modelling_method=BooleanModelingMethodEnum.TRUTH_TABLE)

        network_obj = await rules_with_truth_tables(network_obj=network_object, cancer_type=cancer_type, project_id=project_id)



        #Return zipped txt files
        if response_as_files:
           
            Network_Object_json = network_obj.to_dict()
            TISON_rules_txt = network_obj.to_TISON_rules_txt()
            cytoscape_dataframe = network_obj.to_cytoscape_dataframe()

            # Return zipped txt files
            zip_file = BytesIO()
            with ZipFile(zip_file, "w") as zip_obj:
                zip_obj.writestr("Network_Object.json", json.dumps(Network_Object_json, cls=DateTimeEncoder))
                zip_obj.writestr("TISON_Rules.txt", TISON_rules_txt)
                zip_obj.writestr("Cytoscape.csv", cytoscape_dataframe.to_csv(index=False))

            zip_file.seek(0)

            # Return zipped txt files
            return StreamingResponse(zip_file, media_type="application/zip", headers={
                "Content-Disposition": "attachment; filename=Boolean_Modeling_With_Truth_Tables.zip"
            })

        # Return JSON response
        return {
            "Network_Object": network_obj.to_dict(),
            "TISON_Rules": network_obj.to_TISON_rules_txt(),
            "Cytoscape": cytoscape_dataframe.to_dict(orient="records")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



