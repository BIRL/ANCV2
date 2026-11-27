#create an enum for edge type
from enum import Enum

class EdgeTypeEnum(Enum):
    ACTIVATES = "Activates"
    INHIBITS = "Inhibits"
    PHOSPHORYLATES = "Phosphorylates"
    NO_INFORMATION = "No Information"