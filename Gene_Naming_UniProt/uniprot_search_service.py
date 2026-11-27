# Initialize Ray
import asyncio
import os
import sys
import ray

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, parent_dir)

from Gene_Naming_UniProt.services.ray_task import (
    start_uniprot_naming_service,
)


# Example usage
if __name__ == "__main__":

    context = ray.init()
    print(context.dashboard_url)

    asyncio.run(start_uniprot_naming_service())

    print("\nAll requests completed!")

    # Shutdown Ray
    ray.shutdown()
