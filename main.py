
import os
import uuid
import shutil
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from image_processor import ImageProcessor
from ppt_templates import PPTTemplateManager, TemplateType


class ImageMetadata(BaseModel):
    original_filename: str
    processed_filename: str
    original_size: Dict[str, int]
    processed_size: Dict[str, int]
    aspect_ratio: float
    file_size_bytes: int
    format: str
    file_path: str


class GeneratePPTRequest(BaseModel):
    title: str = "Generated Presentation"
    subtitle: str = ""
    template_type: TemplateType = TemplateType.SINGLE_IMAGE
    slide_title: Optional[str] = None


class GeneratePPTResponse(BaseModel):
    success: bool
    message: str
    ppt_path: Optional[str] = None
    download_url: Optional[str] = None
    generation_time: Optional[str] = None


class TemplateInfo(BaseModel):
    name: str
    description: str
    max_images: int
    recommended_images: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    directories = ["uploads", "templates", "output"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    yield
    pass


app = FastAPI(
    title="PowerPoint Generator API",
    description="Generate PowerPoint presentations from uploaded images with automatic layout arrangement",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/downloads", StaticFiles(directory="output"), name="downloads")

uploaded_images: Dict[str, List[ImageMetadata]] = {}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "PowerPoint Generator API",
        "version": "1.0.0",
        "endpoints": {
            "upload_images": "/upload-images",
            "get_templates": "/templates",
            "generate_ppt": "/generate-ppt",
            "download": "/download/{filename}",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "PPT Generator API"
    }


@app.get("/templates", response_model=Dict[str, TemplateInfo])
async def get_available_templates():
    """
    Get information about available PowerPoint templates.
    
    Returns:
        Dictionary of available templates with their information
    """
    templates = PPTTemplateManager.get_template_info()
    return {
        template_type: TemplateInfo(**info) 
        for template_type, info in templates.items()
    }


@app.post("/upload-images")
async def upload_images(
    files: List[UploadFile] = File(...),
    session_id: Optional[str] = Form(None)
) -> Dict[str, Any]:
    """
    Upload and process images for PPT generation.
    
    Args:
        files: List of image files to upload
        session_id: Optional session ID to group uploads
        
    Returns:
        Upload results with processed image metadata
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Generate session ID if not provided
    if not session_id:
        session_id = str(uuid.uuid4())
    
    # Process each uploaded image
    processed_images = []
    failed_uploads = []
    
    for file in files:
        try:
            # Reset file pointer
            await file.seek(0)
            
            # Process the image
            file_path, metadata = await ImageProcessor.process_uploaded_image(file)
            
            # Create metadata object
            image_metadata = ImageMetadata(**metadata)
            processed_images.append(image_metadata)
            
        except HTTPException as e:
            failed_uploads.append({
                "filename": file.filename,
                "error": e.detail
            })
        except Exception as e:
            failed_uploads.append({
                "filename": file.filename,
                "error": f"Unexpected error: {str(e)}"
            })
    
    # Store processed images for the session
    uploaded_images[session_id] = processed_images
    
    # Suggest best template based on number of images
    suggested_template = PPTTemplateManager.suggest_template(len(processed_images))
    
    return {
        "session_id": session_id,
        "success": len(processed_images) > 0,
        "processed_count": len(processed_images),
        "failed_count": len(failed_uploads),
        "processed_images": processed_images,
        "failed_uploads": failed_uploads,
        "suggested_template": suggested_template,
        "message": f"Successfully processed {len(processed_images)} out of {len(files)} images"
    }


@app.post("/generate-ppt", response_model=GeneratePPTResponse)
async def generate_powerpoint(
    background_tasks: BackgroundTasks,
    session_id: str = Form(...),
    title: str = Form("Generated Presentation"),
    subtitle: str = Form(""),
    template_type: TemplateType = Form(TemplateType.SINGLE_IMAGE),
    slide_title: Optional[str] = Form(None)
):
    """
    Generate PowerPoint presentation from uploaded images.
    
    Args:
        background_tasks: FastAPI background tasks
        session_id: Session ID containing uploaded images
        title: Presentation title
        subtitle: Presentation subtitle
        template_type: Template layout to use
        slide_title: Optional title for image slides
        
    Returns:
        Generation result with download information
    """
    # Check if session exists
    if session_id not in uploaded_images:
        raise HTTPException(status_code=404, detail="Session not found. Please upload images first.")
    
    images = uploaded_images[session_id]
    if not images:
        raise HTTPException(status_code=400, detail="No images found in session")
    
    try:
        start_time = datetime.now()
        
        # Create PPT template manager
        ppt_manager = PPTTemplateManager()
        
        # Create presentation
        ppt_manager.create_presentation(title)
        
        # Add title slide
        ppt_manager.add_title_slide(title, subtitle)
        
        # Get image paths
        image_paths = [img.file_path for img in images]
        
        # Validate template choice based on number of images
        template_info = PPTTemplateManager.get_template_info()
        max_images = template_info[template_type]["max_images"]
        
        if len(image_paths) > max_images:
            # Automatically switch to a more suitable template
            template_type = PPTTemplateManager.suggest_template(len(image_paths))
        
        # Add images slide
        ppt_manager.add_images_slide(image_paths, template_type, slide_title)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_title = safe_title.replace(' ', '_')[:30]
        filename = f"{safe_title}_{timestamp}.pptx"
        output_path = os.path.join("output", filename)
        
        # Save presentation
        ppt_manager.save_presentation(output_path)
        
        generation_time = (datetime.now() - start_time).total_seconds()
        
        # Schedule cleanup of uploaded images
        image_cleanup_paths = [img.file_path for img in images]
        background_tasks.add_task(cleanup_session_files, session_id, image_cleanup_paths)
        
        return GeneratePPTResponse(
            success=True,
            message="PowerPoint presentation generated successfully",
            ppt_path=output_path,
            download_url=f"/download/{filename}",
            generation_time=f"{generation_time:.2f} seconds"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating PowerPoint: {str(e)}")


@app.get("/download/{filename}")
async def download_presentation(filename: str):
    """
    Download generated PowerPoint presentation.
    
    Args:
        filename: Name of the file to download
        
    Returns:
        File response for download
    """
    file_path = os.path.join("output", filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    )


@app.delete("/session/{session_id}")
async def cleanup_session(session_id: str):
    """
    Clean up session data and associated files.
    
    Args:
        session_id: Session ID to clean up
        
    Returns:
        Cleanup result
    """
    if session_id in uploaded_images:
        # Get image paths for cleanup
        image_paths = [img.file_path for img in uploaded_images[session_id]]
        
        # Clean up files
        await ImageProcessor.cleanup_uploaded_files(image_paths)
        
        # Remove from memory
        del uploaded_images[session_id]
        
        return {"message": f"Session {session_id} cleaned up successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")


@app.get("/sessions")
async def list_sessions():
    """
    List all active sessions (for debugging purposes).
    
    Returns:
        List of active sessions
    """
    return {
        "active_sessions": list(uploaded_images.keys()),
        "total_sessions": len(uploaded_images)
    }


async def cleanup_session_files(session_id: str, image_paths: List[str]):
    """
    Background task to clean up session files.
    
    Args:
        session_id: Session ID
        image_paths: List of image file paths to clean up
    """
    try:
        # Clean up uploaded images
        await ImageProcessor.cleanup_uploaded_files(image_paths)
        
        # Remove session from memory
        if session_id in uploaded_images:
            del uploaded_images[session_id]
            
    except Exception:
        # Ignore cleanup errors in background task
        pass




# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Handle HTTP exceptions with proper JSON responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status_code": exc.status_code}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle general exceptions."""
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "details": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
