import os
import json
from fastapi import Depends, FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
import threading
from contextlib import asynccontextmanager

import supabase
import uvicorn
import enums

from STEP_01_nodes_from_GDC_DEGs.routes import router as nodes_from_GDC_DEGs_router
from STEP_02_nodes_from_therapeutics.routes import router as nodes_from_therapeutics_router
from STEP_03_nodes_from_cell_lines.routes import router as nodes_from_cell_lines_router
from STEP_04_nodes_from_TSG_ONG_Panels.routes import router as nodes_from_TSG_ONG_Driver_router
from STEP_05_nodes_enrichment.routes import router as nodes_enrichment_router
from STEP_06_nodes_connectivity.routes import router as nodes_connectivity_router
from Gene_Naming_UniProt.routes import router as genes_naming_uniprot
from STEP_07_Exhautive_Boolean_Modeling.routes import router as exhaustive_boolean_modeling_router
from STEP_08_Create_Network.routes import router as create_network_router
from Emails.routes import router as email_router

from UI_Routes.routes import router as UI_router
from supabase_services import supabase_storage
from utilities.task_queue_service import TaskQueueService
from utilities.redis_startup_check import check_redis_connection

# Create a single TaskQueueService instance
task_queue_service = TaskQueueService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await check_redis_connection()

    # Initialize workers
    #task_queue_service.initialize_workers(num_workers=int(os.getenv("TASK_QUEUE_WORKERS", "1")))

    yield
    # Shutdown: Clean up
    task_queue_service.stop_workers()

app = FastAPI(lifespan=lifespan)

# Parse CLIENT_URL from string to list
client_urls = json.loads(os.getenv("CLIENT_URL", "[]"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=client_urls,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create a dependency to get the TaskQueueService instance
def get_task_queue_service():
    return task_queue_service

app.include_router(UI_router)
app.include_router(nodes_from_GDC_DEGs_router)
app.include_router(nodes_from_therapeutics_router)
app.include_router(nodes_from_cell_lines_router)
app.include_router(nodes_from_TSG_ONG_Driver_router)
app.include_router(nodes_enrichment_router)
app.include_router(nodes_connectivity_router)
app.include_router(genes_naming_uniprot)
app.include_router(exhaustive_boolean_modeling_router)
app.include_router(create_network_router)
app.include_router(email_router)

@app.get("/")
async def root():
    return {"message": "Automatic Network Generation Application!"}


@app.get("/health", status_code=200)
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint for container health monitoring
    """
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8008)
