"""
Image processing utilities for PPT generation.
Handles image uploads, aspect ratio preservation, and resizing.
"""

import io
import os
from typing import Tuple, List, Optional
from PIL import Image, ImageOps
from fastapi import UploadFile, HTTPException


class ImageProcessor:
    """Handles image processing operations for PPT generation."""
    
    # Supported image formats
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
    
    # Maximum file size (10MB)
    MAX_FILE_SIZE = 10 * 1024 * 1024
    
    @classmethod
    async def process_uploaded_image(
        cls, 
        upload_file: UploadFile, 
        max_width: int = 1920, 
        max_height: int = 1080,
        quality: int = 85
    ) -> Tuple[str, dict]:
        """
        Process an uploaded image file.
        
        Args:
            upload_file: FastAPI UploadFile object
            max_width: Maximum width for resizing
            max_height: Maximum height for resizing
            quality: JPEG quality (1-100)
            
        Returns:
            Tuple of (file_path, image_metadata)
        """
        # Validate file
        if not upload_file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        file_ext = os.path.splitext(upload_file.filename.lower())[1]
        if file_ext not in cls.SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format. Supported: {', '.join(cls.SUPPORTED_FORMATS)}"
            )
        
        # Read file content
        content = await upload_file.read()
        if len(content) > cls.MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large (max 10MB)")
        
        # Process image
        try:
            # Open and process the image
            image = Image.open(io.BytesIO(content))
            
            # Get original dimensions
            original_width, original_height = image.size
            original_ratio = original_width / original_height
            
            # Convert to RGB if necessary (for JPEG compatibility)
            if image.mode in ('RGBA', 'LA', 'P'):
                # Create white background for transparent images
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = background
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Apply auto-rotation based on EXIF data
            image = ImageOps.exif_transpose(image)
            
            # Resize while preserving aspect ratio
            resized_image = cls.resize_preserve_ratio(image, max_width, max_height)
            
            # Generate unique filename
            base_name = os.path.splitext(upload_file.filename)[0]
            safe_filename = cls.sanitize_filename(base_name)
            output_filename = f"{safe_filename}_{original_width}x{original_height}.jpg"
            output_path = os.path.join("uploads", output_filename)
            
            # Save processed image
            resized_image.save(output_path, "JPEG", quality=quality, optimize=True)
            
            # Create metadata
            new_width, new_height = resized_image.size
            metadata = {
                "original_filename": upload_file.filename,
                "processed_filename": output_filename,
                "original_size": {"width": original_width, "height": original_height},
                "processed_size": {"width": new_width, "height": new_height},
                "aspect_ratio": original_ratio,
                "file_size_bytes": len(content),
                "format": file_ext.upper().replace('.', ''),
                "file_path": output_path
            }
            
            return output_path, metadata
            
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error processing image: {str(e)}")
    
    @staticmethod
    def resize_preserve_ratio(image: Image.Image, max_width: int, max_height: int) -> Image.Image:
        """
        Resize image while preserving aspect ratio.
        
        Args:
            image: PIL Image object
            max_width: Maximum allowed width
            max_height: Maximum allowed height
            
        Returns:
            Resized PIL Image
        """
        original_width, original_height = image.size
        
        # Calculate ratios
        width_ratio = max_width / original_width
        height_ratio = max_height / original_height
        
        # Use the smaller ratio to ensure image fits within bounds
        ratio = min(width_ratio, height_ratio)
        
        # If image is already smaller, don't upscale
        if ratio >= 1:
            return image
        
        # Calculate new dimensions
        new_width = int(original_width * ratio)
        new_height = int(original_height * ratio)
        
        # Resize image using high-quality resampling
        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for safe file system storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Limit length and strip whitespace
        filename = filename.strip()[:50]
        
        # Ensure filename is not empty
        if not filename:
            filename = "image"
        
        return filename
    
    @staticmethod
    def calculate_best_fit(
        image_width: int, 
        image_height: int, 
        container_width: int, 
        container_height: int
    ) -> Tuple[int, int, int, int]:
        """
        Calculate the best fit dimensions and position for an image in a container.
        
        Args:
            image_width: Original image width
            image_height: Original image height
            container_width: Container width in PowerPoint units
            container_height: Container height in PowerPoint units
            
        Returns:
            Tuple of (fitted_width, fitted_height, x_offset, y_offset)
        """
        # Calculate aspect ratios
        image_ratio = image_width / image_height
        container_ratio = container_width / container_height
        
        if image_ratio > container_ratio:
            # Image is wider than container - fit to width
            fitted_width = container_width
            fitted_height = int(container_width / image_ratio)
            x_offset = 0
            y_offset = (container_height - fitted_height) // 2
        else:
            # Image is taller than container - fit to height
            fitted_height = container_height
            fitted_width = int(container_height * image_ratio)
            x_offset = (container_width - fitted_width) // 2
            y_offset = 0
        
        return fitted_width, fitted_height, x_offset, y_offset
    
    @classmethod
    async def cleanup_uploaded_files(cls, file_paths: List[str]) -> None:
        """
        Clean up uploaded files.
        
        Args:
            file_paths: List of file paths to delete
        """
        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception:
                # Ignore cleanup errors
                pass
