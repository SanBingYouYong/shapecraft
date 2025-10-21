import os
import sys
import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Add parent directory to path to import modules
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

from pipelines.pipeline_utils import RunConfig
from pipelines.run import get_and_from_dag
from utils.logger import Logger, add_json_handler

# Initialize FastAPI app
app = FastAPI(
    title="ShapeCraft API",
    description="REST API for generating 3D shapes from text descriptions",
    version="1.0.0"
)

# Initialize logger
logger = Logger("ShapeCraftServer").get_logger()
add_json_handler(logger)

class ShapeRequest(BaseModel):
    shape_description: str
    config_name: Optional[str] = "fast_good"

class ShapeResponse(BaseModel):
    job_id: str
    status: str
    message: str

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "ShapeCraft API is running"}

@app.post("/generate_shape", response_model=ShapeResponse)
async def generate_shape(request: ShapeRequest):
    """
    Generate a 3D shape from a text description.
    Returns job information - use /download/{job_id} to get the results.
    """
    try:
        # Load configuration
        config = RunConfig.load(request.config_name)
        
        # Call the main function
        job_folder, dag = get_and_from_dag(request.shape_description, config)
        
        # Extract job ID from folder path
        job_id = os.path.basename(job_folder)
        
        return ShapeResponse(
            job_id=job_id,
            status="completed",
            message=f"Shape generation completed successfully for: {request.shape_description}"
        )
        
    except Exception as e:
        logger.error(f"Error generating shape: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Shape generation failed: {str(e)}")

@app.get("/download/{job_id}")
async def download_job(job_id: str):
    """
    Download the job folder as a ZIP file.
    """
    try:
        # Construct job folder path (assuming it's under runs/)
        runs_folder = os.path.join(parent_dir, "runs")
        job_folder = os.path.join(runs_folder, job_id)
        
        if not os.path.exists(job_folder):
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        # Create a temporary ZIP file
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as temp_zip:
            zip_path = temp_zip.name
        
        # Create ZIP file containing the job folder
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            job_path = Path(job_folder)
            for file_path in job_path.rglob('*'):
                if file_path.is_file():
                    # Add file to ZIP with relative path
                    arcname = str(file_path.relative_to(job_path.parent))
                    zipf.write(file_path, arcname)
        
        # Return the ZIP file
        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"{job_id}.zip",
            background=lambda: os.unlink(zip_path)  # Clean up temp file after response
        )
        
    except Exception as e:
        logger.error(f"Error downloading job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")

@app.get("/jobs")
async def list_jobs():
    """
    List all available job IDs.
    """
    try:
        runs_folder = os.path.join(parent_dir, "runs")
        if not os.path.exists(runs_folder):
            return {"jobs": []}
        
        jobs = []
        for item in os.listdir(runs_folder):
            item_path = os.path.join(runs_folder, item)
            if os.path.isdir(item_path):
                jobs.append({
                    "job_id": item,
                    "created_time": os.path.getctime(item_path)
                })
        
        # Sort by creation time, most recent first
        jobs.sort(key=lambda x: x["created_time"], reverse=True)
        
        return {"jobs": jobs}
        
    except Exception as e:
        logger.error(f"Error listing jobs: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list jobs: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    logger = Logger("ShapeCraftLogger").get_logger()
    add_json_handler(logger)
    uvicorn.run(app, host="0.0.0.0", port=8004)