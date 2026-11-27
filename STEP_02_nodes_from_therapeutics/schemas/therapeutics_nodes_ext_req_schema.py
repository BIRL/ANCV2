from fastapi import File, UploadFile
from pydantic import BaseModel
from typing import Dict, List, Optional
from enums import CancerTypeEnum
from STEP_02_nodes_from_therapeutics.services.enums import ClinicalTrialPhaseEnum, FDA_Therapy_Types_Enum, RepairPathwayEnum


class FDATherapyWithRelatedDrugs(BaseModel):
    fda_therapy: FDA_Therapy_Types_Enum
    related_drugs: List[str]

class ApprovedDruggableNodesRequest(BaseModel):
    cancer_type: CancerTypeEnum
    fda_category_to_druglist: List[FDATherapyWithRelatedDrugs]
    response_as_csv_file: bool = False

# class ClinicalTrialPhaseWithDrugList(BaseModel):  #written to show all drug names in trials - ignoring this for the time being
#     clinical_trial_phase: ClinicalTrialPhaseEnum
#     drug_list: List[str]

class ClinicalTrialRequest(BaseModel):
    cancer_type: CancerTypeEnum
    clinical_trial_phases: List[ClinicalTrialPhaseEnum]
    # clinical_trial_phases_to_druglist: List[ClinicalTrialPhaseWithDrugList]
    response_as_csv_file: bool = False

# Define Pydantic model for getting the repair pathway nodes
class RepairRequest(BaseModel):
    repair_pathway: Optional[List[RepairPathwayEnum]] = []
    response_as_csv_file: bool = False


