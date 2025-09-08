import os
import uuid
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from image_processor import ImageProcessor


class TemplateType(str, Enum):
    """Available PPT template types."""
    SINGLE_IMAGE = "single_image"
    TWO_IMAGES_HORIZONTAL = "two_images_horizontal"
    TWO_IMAGES_VERTICAL = "two_images_vertical"
    FOUR_IMAGES_GRID = "four_images_grid"
    SIX_IMAGES_GRID = "six_images_grid"
    COLLAGE_MIXED = "collage_mixed"
    TITLE_WITH_IMAGES = "title_with_images"


class PPTTemplateManager:
    """Manages PowerPoint template creation and image arrangement."""
    
    # Standard slide dimensions (16:9 aspect ratio)
    SLIDE_WIDTH = Inches(13.333)
    SLIDE_HEIGHT = Inches(7.5)
    
    # Margin settings
    MARGIN = Inches(0.5)
    SMALL_MARGIN = Inches(0.25)
    
    def __init__(self):
        """Initialize the template manager."""
        self.presentation = None
        self.slide_layouts = {}
        
    def create_presentation(self, title: str = "Generated Presentation") -> Presentation:
        """
        Create a new PowerPoint presentation.
        
        Args:
            title: Title for the presentation
            
        Returns:
            PowerPoint presentation object
        """
        self.presentation = Presentation()
        
        # Set presentation properties
        if hasattr(self.presentation.core_properties, 'title'):
            self.presentation.core_properties.title = title
        
        return self.presentation
    
    def add_title_slide(self, title: str, subtitle: str = "") -> None:
        """
        Add a title slide to the presentation.
        
        Args:
            title: Main title text
            subtitle: Subtitle text
        """
        if not self.presentation:
            self.create_presentation()
        
        # Use title slide layout (index 0)
        title_slide_layout = self.presentation.slide_layouts[0]
        slide = self.presentation.slides.add_slide(title_slide_layout)
        
        # Set title and subtitle
        title_shape = slide.shapes.title
        title_shape.text = title
        
        if subtitle and len(slide.placeholders) > 1:
            subtitle_shape = slide.placeholders[1]
            subtitle_shape.text = subtitle
    
    def add_images_slide(
        self, 
        image_paths: List[str], 
        template_type: TemplateType = TemplateType.SINGLE_IMAGE,
        slide_title: Optional[str] = None
    ) -> None:
        """
        Add a slide with images arranged according to the template.
        
        Args:
            image_paths: List of image file paths
            template_type: Template layout to use
            slide_title: Optional title for the slide
        """
        if not self.presentation:
            self.create_presentation()
        
        # Use blank slide layout
        blank_slide_layout = self.presentation.slide_layouts[6]  # Blank layout
        slide = self.presentation.slides.add_slide(blank_slide_layout)
        
        # Add title if provided
        title_height = 0
        if slide_title:
            title_height = self._add_slide_title(slide, slide_title)
        
        # Arrange images based on template type
        self._arrange_images_on_slide(slide, image_paths, template_type, title_height)
    
    def _add_slide_title(self, slide, title: str) -> int:
        """
        Add a title to the slide and return its height.
        
        Args:
            slide: PowerPoint slide object
            title: Title text
            
        Returns:
            Height of the title area in EMU units
        """
        title_height = Inches(1)
        
        # Add title text box
        title_box = slide.shapes.add_textbox(
            left=self.MARGIN,
            top=self.SMALL_MARGIN,
            width=self.SLIDE_WIDTH - (2 * self.MARGIN),
            height=title_height
        )
        
        text_frame = title_box.text_frame
        text_frame.text = title
        text_frame.paragraphs[0].font.size = Pt(32)
        text_frame.paragraphs[0].font.bold = True
        text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        
        return title_height
    
    def _arrange_images_on_slide(
        self, 
        slide, 
        image_paths: List[str], 
        template_type: TemplateType,
        title_height: int = 0
    ) -> None:
        """
        Arrange images on slide based on template type.
        
        Args:
            slide: PowerPoint slide object
            image_paths: List of image file paths
            template_type: Template layout to use
            title_height: Height reserved for title
        """
        available_height = self.SLIDE_HEIGHT - title_height - (2 * self.MARGIN)
        available_width = self.SLIDE_WIDTH - (2 * self.MARGIN)
        top_offset = self.MARGIN + title_height
        left_offset = self.MARGIN
        
        if template_type == TemplateType.SINGLE_IMAGE:
            self._add_single_image(slide, image_paths[0], left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.TWO_IMAGES_HORIZONTAL:
            self._add_two_images_horizontal(slide, image_paths[:2], left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.TWO_IMAGES_VERTICAL:
            self._add_two_images_vertical(slide, image_paths[:2], left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.FOUR_IMAGES_GRID:
            self._add_four_images_grid(slide, image_paths[:4], left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.SIX_IMAGES_GRID:
            self._add_six_images_grid(slide, image_paths[:6], left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.COLLAGE_MIXED:
            self._add_collage_mixed(slide, image_paths, left_offset, top_offset, available_width, available_height)
        
        elif template_type == TemplateType.TITLE_WITH_IMAGES:
            self._add_title_with_images(slide, image_paths, left_offset, top_offset, available_width, available_height)
    
    def _add_single_image(self, slide, image_path: str, left: int, top: int, width: int, height: int) -> None:
        """Add a single centered image to the slide."""
        if not os.path.exists(image_path):
            return
        
        # Get image dimensions for aspect ratio calculation
        from PIL import Image
        with Image.open(image_path) as img:
            img_width, img_height = img.size
        
        # Calculate best fit
        fitted_width, fitted_height, x_offset, y_offset = ImageProcessor.calculate_best_fit(
            img_width, img_height, width, height
        )
        
        # Add image with preserved aspect ratio
        slide.shapes.add_picture(
            image_path,
            left + x_offset,
            top + y_offset,
            fitted_width,
            fitted_height
        )
    
    def _add_two_images_horizontal(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add two images side by side."""
        image_width = (width - self.SMALL_MARGIN) // 2
        
        for i, image_path in enumerate(image_paths[:2]):
            if os.path.exists(image_path):
                x_pos = left + i * (image_width + self.SMALL_MARGIN)
                self._add_single_image(slide, image_path, x_pos, top, image_width, height)
    
    def _add_two_images_vertical(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add two images stacked vertically."""
        image_height = (height - self.SMALL_MARGIN) // 2
        
        for i, image_path in enumerate(image_paths[:2]):
            if os.path.exists(image_path):
                y_pos = top + i * (image_height + self.SMALL_MARGIN)
                self._add_single_image(slide, image_path, left, y_pos, width, image_height)
    
    def _add_four_images_grid(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add four images in a 2x2 grid."""
        image_width = (width - self.SMALL_MARGIN) // 2
        image_height = (height - self.SMALL_MARGIN) // 2
        
        positions = [
            (0, 0), (1, 0),  # Top row
            (0, 1), (1, 1)   # Bottom row
        ]
        
        for i, image_path in enumerate(image_paths[:4]):
            if os.path.exists(image_path):
                col, row = positions[i]
                x_pos = left + col * (image_width + self.SMALL_MARGIN)
                y_pos = top + row * (image_height + self.SMALL_MARGIN)
                self._add_single_image(slide, image_path, x_pos, y_pos, image_width, image_height)
    
    def _add_six_images_grid(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add six images in a 3x2 grid."""
        image_width = (width - 2 * self.SMALL_MARGIN) // 3
        image_height = (height - self.SMALL_MARGIN) // 2
        
        positions = [
            (0, 0), (1, 0), (2, 0),  # Top row
            (0, 1), (1, 1), (2, 1)   # Bottom row
        ]
        
        for i, image_path in enumerate(image_paths[:6]):
            if os.path.exists(image_path):
                col, row = positions[i]
                x_pos = left + col * (image_width + self.SMALL_MARGIN)
                y_pos = top + row * (image_height + self.SMALL_MARGIN)
                self._add_single_image(slide, image_path, x_pos, y_pos, image_width, image_height)
    
    def _add_collage_mixed(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add images in a mixed collage layout."""
        # This creates a dynamic collage based on the number of images
        num_images = len(image_paths)
        
        if num_images == 1:
            self._add_single_image(slide, image_paths[0], left, top, width, height)
        elif num_images == 2:
            self._add_two_images_horizontal(slide, image_paths, left, top, width, height)
        elif num_images == 3:
            # One large on left, two small on right
            large_width = width * 2 // 3
            small_width = width - large_width - self.SMALL_MARGIN
            small_height = (height - self.SMALL_MARGIN) // 2
            
            self._add_single_image(slide, image_paths[0], left, top, large_width, height)
            
            for i, image_path in enumerate(image_paths[1:3]):
                if os.path.exists(image_path):
                    y_pos = top + i * (small_height + self.SMALL_MARGIN)
                    self._add_single_image(slide, image_path, left + large_width + self.SMALL_MARGIN, y_pos, small_width, small_height)
        else:
            # Use grid layout for 4+ images
            self._add_four_images_grid(slide, image_paths, left, top, width, height)
    
    def _add_title_with_images(self, slide, image_paths: List[str], left: int, top: int, width: int, height: int) -> None:
        """Add images with a prominent title area."""
        # Reserve space for a larger title
        title_area_height = height // 4
        image_area_height = height - title_area_height
        
        # Add images in the remaining space
        self._add_collage_mixed(slide, image_paths, left, top + title_area_height, width, image_area_height)
    
    def save_presentation(self, output_path: str) -> str:
        """
        Save the presentation to a file.
        
        Args:
            output_path: Path where to save the presentation
            
        Returns:
            Full path of the saved file
        """
        if not self.presentation:
            raise ValueError("No presentation to save")
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        self.presentation.save(output_path)
        return output_path
    
    @classmethod
    def get_template_info(cls) -> Dict[str, Dict[str, Any]]:
        """
        Get information about available templates.
        
        Returns:
            Dictionary with template information
        """
        return {
            TemplateType.SINGLE_IMAGE: {
                "name": "Single Image",
                "description": "One large image centered on the slide",
                "max_images": 1,
                "recommended_images": 1
            },
            TemplateType.TWO_IMAGES_HORIZONTAL: {
                "name": "Two Images - Horizontal",
                "description": "Two images side by side",
                "max_images": 2,
                "recommended_images": 2
            },
            TemplateType.TWO_IMAGES_VERTICAL: {
                "name": "Two Images - Vertical",
                "description": "Two images stacked vertically",
                "max_images": 2,
                "recommended_images": 2
            },
            TemplateType.FOUR_IMAGES_GRID: {
                "name": "Four Images Grid",
                "description": "Four images arranged in a 2x2 grid",
                "max_images": 4,
                "recommended_images": 4
            },
            TemplateType.SIX_IMAGES_GRID: {
                "name": "Six Images Grid",
                "description": "Six images arranged in a 3x2 grid",
                "max_images": 6,
                "recommended_images": 6
            },
            TemplateType.COLLAGE_MIXED: {
                "name": "Mixed Collage",
                "description": "Dynamic arrangement based on number of images",
                "max_images": 10,
                "recommended_images": 3
            },
            TemplateType.TITLE_WITH_IMAGES: {
                "name": "Title with Images",
                "description": "Prominent title area with images below",
                "max_images": 8,
                "recommended_images": 4
            }
        }
    
    @classmethod
    def suggest_template(cls, num_images: int) -> TemplateType:
        """
        Suggest the best template based on number of images.
        
        Args:
            num_images: Number of images to arrange
            
        Returns:
            Recommended template type
        """
        if num_images == 1:
            return TemplateType.SINGLE_IMAGE
        elif num_images == 2:
            return TemplateType.TWO_IMAGES_HORIZONTAL
        elif num_images == 3:
            return TemplateType.COLLAGE_MIXED
        elif num_images == 4:
            return TemplateType.FOUR_IMAGES_GRID
        elif num_images <= 6:
            return TemplateType.SIX_IMAGES_GRID
        else:
            return TemplateType.COLLAGE_MIXED
