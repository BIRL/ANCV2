from typing import List, Optional, Type, TypeVar, Generic, Any
from pydantic import BaseModel
from supabase_services.supabase_client import supabase_client

T = TypeVar("T", bound=BaseModel)  # Generic type for Pydantic models


class BaseRepository(Generic[T]):
    def __init__(self, table_name: str, model: Type[T]):
        """
        Initialize the BaseRepository with a table name, a Supabase client, and a Pydantic model.

        Args:
            table_name (str): The name of the table this repository will interact with.
            model (Type[T]): The Pydantic model corresponding to the table.
        """
        self.table_name = table_name
        self.supabase_client = supabase_client
        self.model = model

    async def get_all(self) -> List[T]:
        """
        Fetch all records from the table.

        Returns:
            List[T]: A list of all records mapped to Pydantic objects.
        """
        try:
            response = self.supabase_client.table(self.table_name).select("*").execute()
            return [self.model(**item) for item in response.data]
        except Exception as e:
            raise Exception(
                f"Unexpected error fetching all records from table '{self.table_name}': {str(e)}"
            )

    async def get_by_id(self, record_id: int) -> Optional[T]:
        """
        Fetch a single record by its ID.

        Args:
            record_id (int): The ID of the record to fetch.

        Returns:
            Optional[T]: The record mapped to a Pydantic object if found, else None.
        """
        try:
            response = (
                self.supabase_client.table(self.table_name)
                .select("*")
                .eq("id", record_id)
                .execute()
            )
            return self.model(**response.data[0]) if response.data else None
        except Exception as e:
            raise Exception(
                f"Unexpected error fetching record with ID {record_id} from table '{self.table_name}': {str(e)}"
            )

    async def create(self, data: T) -> T:
        """
        Insert a new record into the table.

        Args:
            data (T): The Pydantic model representing the new record.

        Returns:
            T: The inserted record mapped to a Pydantic object.
        """
        try:
            response = (
                self.supabase_client.table(self.table_name)
                .insert(data.model_dump(exclude_none=True))
                .execute()
            )
            return self.model(**response.data[0])
        except Exception as e:
            raise Exception(
                f"Unexpected error creating record in table '{self.table_name}': {str(e)}"
            )

    async def bulk_create(self, data: List[T]) -> List[T]:
        """
        Insert multiple new records into the table.

        Args:
            data (List[T]): A list of Pydantic models representing the new records.

        Returns:
            List[T]: The inserted records mapped to Pydantic objects.
        """
        try:
            response = (
                self.supabase_client.table(self.table_name)
                .insert([item.model_dump() for item in data])
                .execute()
            )
            return [self.model(**item) for item in response.data]
        except Exception as e:
            raise Exception(
                f"Unexpected error creating records in table '{self.table_name}': {str(e)}"
            )

    async def update(self, record_id: int, data: T) -> T:
        """
        Update an existing record by its ID.

        Args:
            record_id (int): The ID of the record to update.
            data (T): The Pydantic model representing the updated data.

        Returns:
            T: The updated record mapped to a Pydantic object.
        """
        try:
            response = (
                self.supabase_client.table(self.table_name)
                .update(data.model_dump(exclude_unset=True))
                .eq("id", record_id)
                .execute()
            )
            return self.model(**response.data[0])
        except Exception as e:
            raise Exception(
                f"Unexpected error updating record with ID {record_id} in table '{self.table_name}': {str(e)}"
            )

    async def delete(self, record_id: int) -> None:
        """
        Delete a record by its ID.

        Args:
            record_id (int): The ID of the record to delete.
        """
        try:
            self.supabase_client.table(self.table_name).delete().eq(
                "id", record_id
            ).execute()
        except Exception as e:
            raise Exception(
                f"Unexpected error deleting record with ID {record_id} from table '{self.table_name}': {str(e)}"
            )
