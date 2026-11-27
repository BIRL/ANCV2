# Define the list of predefined cancer types
from enum import Enum

# Enum for TSG, ONG, and driver genes
class Signature_Gene_Types_Enum(str, Enum):
    Tumor_suppressor = "Tumor_Suppressor"
    Oncogene = "Oncogene"
    Driver = "Driver"
    #Panel = "Panel"