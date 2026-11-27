# Define the list of predefined cancer types
from enum import Enum

# Enum for Therapy Types
class FDA_Therapy_Types_Enum(str, Enum):
    chemotherapy = "Chemotherapy"
    targeted_therapy = "Targeted Therapy"  
    immunotherapy = "Immunotherapy"
    hormonal_therapy = "Hormonal Therapy"
    other_category = "Other Category"
   
# Enum for Clinical Trial Phases
class ClinicalTrialPhaseEnum(str, Enum):
    EARLY_PHASE_1 = "Early Phase 1"
    PHASE_1 = "Phase 1"
    PHASE_2 = "Phase 2"
    PHASE_3 = "Phase 3"
    PHASE_4 = "Phase 4"

class RepairPathwayEnum(str, Enum):
    dna_damage_signaling = "DNA damage signaling"
    direct_reversal_repair = "Direct reversal repair"
    base_excision_repair = "Base excision repair"
    nucleotide_excision_repair = "Nucleotide excision repair"
    mismatch_repair = "Mismatch repair"
    homologous_recombination_repair = "Homologous recombination repair"
    microhomology_mediated_end_joining = "Microhomology-mediated end joining"
    nonhomologous_end_joining = "Nonhomologous end-joining"
    translesion_synthesis_dna_damage_bypasses_checkpoint = "Translesion synthesis (DNA damage bypass)"
    fanconi_anemia_pathway = "Fanconi anemia pathway"