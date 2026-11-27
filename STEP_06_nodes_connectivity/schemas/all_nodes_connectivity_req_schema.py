from pydantic import BaseModel, condecimal


# Define Pydantic model
class NodeConnectivityRequest(BaseModel):
    response_as_csv_file: bool = False