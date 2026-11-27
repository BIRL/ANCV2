from pydantic import BaseModel, Field, model_validator, EmailStr, field_validator
from typing import List, Optional, Dict
from STEP_02_nodes_from_therapeutics.schemas.therapeutics_nodes_ext_req_schema import FDATherapyWithRelatedDrugs
from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum, ClinicalTrialPhaseEnum, RepairPathwayEnum
from STEP_04_nodes_from_TSG_ONG_Panels.services.enums import Signature_Gene_Types_Enum
from STEP_05_nodes_enrichment.services.enums import Enrichment_Library_Types_Enum, EnrichrFiles, MSigDBFiles
from STEP_07_Exhautive_Boolean_Modeling.enums import BooleanModelingMethodEnum
from STEP_08_Create_Network.services.enums import NodeSetToBeEnriched
from enums import CancerTypeEnum


class NetworkFormRequest(BaseModel):
    # Step 1: Cancer Type Section
    cancer_type: CancerTypeEnum = Field(
        description="Select cancer type (required)",
    )
    
    # Step 2: Gene Expression Parameters
    gene_expression: bool = Field(default=False, description="Perform gene expression analysis")
    degs_project: Optional[str] = Field(
        default=None,
        description="Project ID to filter DEGs"
    )
    min_log2_fold_change: float = Field(
        default=-2.5, 
        ge=-10, 
        le=10, 
        description="Minimum log2 fold change (between -10 and 10)"
    )
    max_log2_fold_change: float = Field(
        default=2.5, 
        ge=-10, 
        le=10, 
        description="Maximum log2 fold change (between -10 and 10)"
    )
    p_value: float = Field(
        default=0.05, 
        ge=0,
        le=1, 
        description="p-value threshold (between 0 and 1)"
    )
    download_degs_files: bool = Field(default=False, description="Return DEGs as CSV")
    
    # Step 3: Mutational Frequency Section
    get_frequently_mutated_nodes: bool = Field(default=False, description="Return mutational frequency nodes")
    download_frequently_mutated_nodes_files: bool = Field(default=False, description="Return mutational frequency as CSV")
    
    # Step 4: FDA Approved Therapies Section
    fda_approved_therapies: List[FDATherapyWithRelatedDrugs] = Field(
        default=[],
        description="Select FDA approved drug categories"
    )

    @field_validator('fda_approved_therapies', mode='before')
    @classmethod
    def validate_fda_approved_therapies(cls, v):
        """Validate and fix malformed FDA approved therapies data"""
        if not v:
            return v
        
        processed_therapies = []
        for therapy in v:
            if isinstance(therapy, str):
                # Handle malformed JSON string format
                try:
                    # Clean up the string and parse it
                    cleaned_str = therapy.replace("'", '"').replace(" ", "")
                    import json
                    therapy_dict = json.loads(cleaned_str)
                    
                    # Extract fda_therapy and related_drugs
                    fda_therapy_value = therapy_dict.get('fda_therapy')
                    related_drugs = therapy_dict.get('related_drugs', [])
                    
                    # If fda_therapy is empty, try to infer from related_drugs
                    if not fda_therapy_value and related_drugs:
                        # Try to map drugs to therapy categories based on the specific drugs mentioned
                        if any('dexamethasone' in drug.lower() for drug in related_drugs):
                            fda_therapy_value = "Chemotherapy"
                        elif any('temodar' in drug.lower() or 'temozolomide' in drug.lower() for drug in related_drugs):
                            fda_therapy_value = "Targeted Therapy"
                        else:
                            fda_therapy_value = "Other Category"
                    
                    if fda_therapy_value:
                        # Create proper FDATherapyWithRelatedDrugs object
                        from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum
                        try:
                            fda_therapy_enum = FDA_Therapy_Types_Enum(fda_therapy_value)
                            processed_therapies.append(FDATherapyWithRelatedDrugs(
                                fda_therapy=fda_therapy_enum,
                                related_drugs=related_drugs
                            ))
                        except ValueError:
                            # If the therapy type doesn't match any enum, skip it
                            continue
                except (json.JSONDecodeError, Exception):
                    # If parsing fails, skip this therapy
                    continue
            elif isinstance(therapy, dict):
                # Handle dictionary format
                try:
                    fda_therapy_value = therapy.get('fda_therapy')
                    related_drugs = therapy.get('related_drugs', [])
                    
                    if fda_therapy_value:
                        from STEP_02_nodes_from_therapeutics.services.enums import FDA_Therapy_Types_Enum
                        fda_therapy_enum = FDA_Therapy_Types_Enum(fda_therapy_value)
                        processed_therapies.append(FDATherapyWithRelatedDrugs(
                            fda_therapy=fda_therapy_enum,
                            related_drugs=related_drugs
                        ))
                except (ValueError, Exception):
                    continue
            elif isinstance(therapy, FDATherapyWithRelatedDrugs):
                # Already in correct format
                processed_therapies.append(therapy)
        
        return processed_therapies
    download_fda_approved_therapies_files: bool = Field(
        default=False,
        description="Return FDA approved therapies as CSV"
    )

    # Step 5: Clinical Trials Section
    clinical_trial_phases: List[ClinicalTrialPhaseEnum] = Field(
        default=[],
        description="Select clinical trial phases to include"
    )
    download_clinical_trial_files: bool = Field(
        default=False,
        description="Return clinical trials as CSV"
    )
    
    # Step 6: Experimental Therapies Section
    exp_therapies: bool = Field(default=False, description="Include experimental therapies")
    exp_therapies_z_score: float = Field(
        default=0,
        ge=-99,
        le=99,
        description="Z-score value between -99 and 99"
    )
    download_exp_therapies_files: bool = Field(
        default=False, 
        description="Return z-score filtered nodes as CSV"
    )
    
    # Step 7: Repair Pathway Section
    repair_pathways: List[RepairPathwayEnum] = Field(
        default=[],
        description="List of repair pathways to process"
    )
    download_repair_pathways_files: bool = Field(
        default=False,
        description="Return repair pathway nodes as CSV"
    )
    
    # Step 8: Signature Genes Section
    signature_genes: List[Signature_Gene_Types_Enum] = Field(
        default=[],
        description="List of gene types for cancer signature analysis"
    )
    panels_enabled: bool = Field(
        default=False,
        description="Enable panel panels"
    )
    panels: Optional[List[str]] = Field(
        default=[],
        description="List of panels to use for signature gene analysis"
    )
    download_signature_genes_files: bool = Field(
        default=False,
        description="Return cancer signature genes as CSV"
    )

    # Step 9: Node Enrichment Section
    node_enrichment: bool = Field(
        default=False, 
        description="Perform node enrichment analysis"
    )
    enrichment_libraries: Optional[Enrichment_Library_Types_Enum] = Field(
        default=None,
        description="Select a library type (MSigDB or Enrichr)"
    )
    # enrichment_library_files: Optional[List[EnrichrFiles] | List[MSigDBFiles]] = Field(
    #     default=[],
    #     description="List of library files to use for enrichment"
    # )
    enrichment_library_files: Optional[List[str]] = Field(
        default=[],
        description="List of library files to use for enrichment"
    )
    node_sets_to_be_enriched: Optional[List[NodeSetToBeEnriched]] = Field(
        default=[],
        description="List of node sets to be enriched"
    )
    min_gene_set_size: int = Field(
        default=5, 
        ge=1, 
        le=500, 
        description="Minimum gene set size for enrichment analysis (1-500)"
    )
    max_gene_set_size: int = Field(
        default=500, 
        ge=1, 
        le=500, 
        description="Maximum gene set size for enrichment analysis (1-500)"
    )
    padjust_threshold: float = Field(
        default=0.05, 
        gt=0, 
        le=1, 
        description="P-adjusted threshold for enrichment analysis (0-1)"
    )
    download_enrichment_files: bool = Field(
        default=False,
        description="Return enrichment results as CSV files"
    )

    # Step 10: Edge Connectivity Section
    edge_connectivity: bool = Field(
        default=False,
        description="Perform edge connectivity analysis"
    )
    download_edge_connectivity_files: bool = Field(
        default=False,
        description="Return edge connectivity as CSV"
    )

    # Step 11: Boolean Modeling Section
    boolean_modelling: bool = Field(
        default=False,
        description="Perform boolean modeling analysis"
    )
    boolean_modelling_project: str = Field(
        description="Select a boolean modelling project (required when boolean_modelling is true)"
    )
    boolean_modelling_method: Optional[BooleanModelingMethodEnum] = Field(
        description="Select a boolean modelling method (required when boolean_modelling is true)"
    )
    download_boolean_modelling_files: bool = Field(
        default=False,
        description="Return boolean modeling results as CSV"
    )

    # Step 12: Contact Information Section
    user_email: EmailStr = Field(
        description="Email address for contact information"
    )


    # Cross-field validation
    @model_validator(mode='after')
    def validate_fields(self) -> 'NetworkFormRequest':
        # Validate gene set sizes
        if self.min_gene_set_size > self.max_gene_set_size:
            raise ValueError('Maximum gene set size must be greater than or equal to minimum gene set size')
        
        # Validate log2 fold change values
        if self.min_log2_fold_change > self.max_log2_fold_change:
            raise ValueError('Minimum Log₂ Fold Change must be less than Maximum Log₂ Fold Change')
            
        # Validate node enrichment requirements
        if self.node_enrichment:
            if not self.enrichment_libraries:
                raise ValueError('Please select a database for enrichment')
            if not self.enrichment_library_files:
                raise ValueError('Please select at least one enrichment library file')
            if not self.node_sets_to_be_enriched:
                raise ValueError('Please select at least one node set to enrich')
        
        # Validate boolean modelling method
        if self.boolean_modelling and not self.boolean_modelling_method:
            raise ValueError('Please select a boolean modelling method')
        
        # Validate panel panels
        if self.panels_enabled and not self.panels:
            raise ValueError('Please select at least one panel')
        
        return self

    model_config = {
        'extra': 'forbid',
        'validate_assignment': True,
    }

class NetworkFormResponse(BaseModel):
    status: str
    message: str
    data: dict
    response_as_csv_file: bool