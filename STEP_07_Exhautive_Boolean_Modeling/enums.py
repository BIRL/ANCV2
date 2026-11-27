from enum import Enum


class BooleanModelingMethodEnum(str, Enum):
    TRUTH_TABLE = "Sample Data to Truth Table"
    EM = "Expectation Maximization"
    #NCF = "Nested Canalization Function"

    @classmethod
    def from_string(cls, method_name: str) -> "BooleanModelingMethodEnum":
        """Get enum member by case-insensitive name."""
        for member in cls:
            if member.name.lower() == method_name.lower():
                return member
        raise ValueError(f"{method_name} is not a valid {cls.__name__}")
