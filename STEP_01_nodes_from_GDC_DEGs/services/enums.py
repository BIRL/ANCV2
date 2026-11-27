# Define the list of predefined cancer types
from enum import Enum

# Enum for Cancer Types
class GDC_SampleTypes(str, Enum):
    cancer = "Primary Tumor"
    normal = "Solid Tissue Normal"


