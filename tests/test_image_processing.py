import pytest
import base64
import io
from PIL import Image
import tempfile
import os

import sys
sys.path.append('..')

from app import encode_image_to_base64, decode_base64_to_image


class TestImageProcessing:
    """Test suite for image encoding and decoding functions"""
    
    @pytest.fixture
    def sample_image(self):
        """Create a sample PIL Image for testing"""
        # Create a simple 100x100 red image
        image = Image.new('RGB', (100, 100), color='red')
        return image
    
    @pytest.fixture
    def sample_png_image(self):
        """Create a sample PNG image with transparency"""
        image = Image.new('RGBA', (50, 50), color=(255, 0, 0, 128))  # Semi-transparent red
        return image
    
    @pytest.fixture
    def large_image(self):
        """Create a larger image for testing performance"""
        image = Image.new('RGB', (1000, 1000), color='blue')
        return image
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_encode_image_to_base64_basic(self, sample_image):
        """Test basic image encoding to base64"""
        result = encode_image_to_base64(sample_image)
        
        # Check that result is a string
        assert isinstance(result, str)
        
        # Check that result is valid base64
        try:
            base64.b64decode(result)
        except Exception:
            pytest.fail("Result is not valid base64")
        
        # Check that result is not empty
        assert len(result) > 0
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_decode_base64_to_image_basic(self, sample_image):
        """Test basic base64 decoding to image"""
        # First encode the image
        encoded = encode_image_to_base64(sample_image)
        
        # Then decode it back
        decoded = decode_base64_to_image(encoded)
        
        # Check that we got an image back
        assert isinstance(decoded, Image.Image)
        
        # Check that dimensions match
        assert decoded.size == sample_image.size
        
        # Check that mode is preserved (or converted to RGB)
        assert decoded.mode in ['RGB', 'RGBA']
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_encode_decode_roundtrip(self, sample_image):
        """Test that encoding and decoding preserves image data"""
        # Encode then decode
        encoded = encode_image_to_base64(sample_image)
        decoded = decode_base64_to_image(encoded)
        
        # Images should have same dimensions
        assert decoded.size == sample_image.size
        
        # Convert both to RGB for comparison
        original_rgb = sample_image.convert('RGB')
        decoded_rgb = decoded.convert('RGB')
        
        # Check that pixel data is similar (PNG compression may cause slight differences)
        # We'll check a few sample pixels
        assert original_rgb.getpixel((0, 0)) == decoded_rgb.getpixel((0, 0))
        assert original_rgb.getpixel((50, 50)) == decoded_rgb.getpixel((50, 50))
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_encode_png_with_transparency(self, sample_png_image):
        """Test encoding PNG images with transparency"""
        encoded = encode_image_to_base64(sample_png_image)
        decoded = decode_base64_to_image(encoded)
        
        assert isinstance(decoded, Image.Image)
        assert decoded.size == sample_png_image.size
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_decode_invalid_base64(self):
        """Test decoding invalid base64 strings"""
        invalid_base64 = "this_is_not_valid_base64!"
        
        # Should return None for invalid base64
        result = decode_base64_to_image(invalid_base64)
        assert result is None
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_decode_valid_base64_invalid_image(self):
        """Test decoding valid base64 that's not an image"""
        # Create valid base64 that's not an image
        text_data = b"This is just text, not an image"
        valid_base64 = base64.b64encode(text_data).decode()
        
        # Should return None for invalid image data
        result = decode_base64_to_image(valid_base64)
        assert result is None
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_empty_base64_string(self):
        """Test decoding empty base64 string"""
        result = decode_base64_to_image("")
        assert result is None
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_different_image_formats(self):
        """Test encoding images in different formats"""
        # Test with different image modes
        formats_to_test = [
            Image.new('RGB', (10, 10), color='red'),      # RGB
            Image.new('RGBA', (10, 10), color='blue'),    # RGBA with alpha
            Image.new('L', (10, 10), color=128),          # Grayscale
            Image.new('P', (10, 10), color=64),           # Palette mode
        ]
        
        for img in formats_to_test:
            encoded = encode_image_to_base64(img)
            decoded = decode_base64_to_image(encoded)
            
            assert isinstance(decoded, Image.Image)
            assert decoded.size == img.size
    
    @pytest.mark.slow
    @pytest.mark.image
    def test_large_image_encoding(self, large_image):
        """Test encoding and decoding large images"""
        encoded = encode_image_to_base64(large_image)
        decoded = decode_base64_to_image(encoded)
        
        assert isinstance(decoded, Image.Image)
        assert decoded.size == large_image.size
        
        # Check that encoded string is reasonably sized (large but not excessive)
        assert len(encoded) > 1000  # Should be substantial
        assert len(encoded) < 10000000  # But not too huge (less than 10MB as string)
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_encoding_preserves_color_accuracy(self):
        """Test that encoding preserves color accuracy"""
        # Create image with specific colors
        colors = [
            (255, 0, 0),    # Red
            (0, 255, 0),    # Green
            (0, 0, 255),    # Blue
            (255, 255, 255), # White
            (0, 0, 0),      # Black
            (128, 128, 128) # Gray
        ]
        
        for color in colors:
            img = Image.new('RGB', (10, 10), color=color)
            encoded = encode_image_to_base64(img)
            decoded = decode_base64_to_image(encoded)
            
            # Check that the color is preserved (center pixel)
            decoded_color = decoded.getpixel((5, 5))
            assert decoded_color == color, f"Color {color} was not preserved, got {decoded_color}"
    
    @pytest.mark.integration
    @pytest.mark.image
    def test_real_image_file_processing(self):
        """Test processing with actual image files"""
        # Create a temporary image file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
            # Create and save a test image
            test_image = Image.new('RGB', (200, 200), color='purple')
            test_image.save(temp_file.name, 'PNG')
            temp_file_path = temp_file.name
        
        try:
            # Load the image file
            loaded_image = Image.open(temp_file_path)
            
            # Test our encoding/decoding process
            encoded = encode_image_to_base64(loaded_image)
            decoded = decode_base64_to_image(encoded)
            
            assert isinstance(decoded, Image.Image)
            assert decoded.size == loaded_image.size
            
        finally:
            # Cleanup
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_base64_string_characteristics(self, sample_image):
        """Test characteristics of base64 encoded strings"""
        encoded = encode_image_to_base64(sample_image)
        
        # Base64 strings should only contain valid base64 characters
        valid_chars = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=')
        assert all(c in valid_chars for c in encoded)
        
        # Base64 strings should be divisible by 4 (with padding)
        assert len(encoded) % 4 == 0
        
        # Should not contain newlines or whitespace
        assert '\n' not in encoded
        assert ' ' not in encoded
        assert '\r' not in encoded
        assert '\t' not in encoded


class TestImageProcessingEdgeCases:
    """Test edge cases and error conditions"""
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_none_input_encode(self):
        """Test encoding None input"""
        with pytest.raises(AttributeError):
            encode_image_to_base64(None)
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_none_input_decode(self):
        """Test decoding None input"""
        result = decode_base64_to_image(None)
        assert result is None
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_minimal_image(self):
        """Test with minimal 1x1 pixel image"""
        tiny_image = Image.new('RGB', (1, 1), color='white')
        encoded = encode_image_to_base64(tiny_image)
        decoded = decode_base64_to_image(encoded)
        
        assert isinstance(decoded, Image.Image)
        assert decoded.size == (1, 1)
        assert decoded.getpixel((0, 0)) == (255, 255, 255)
    
    @pytest.mark.unit
    @pytest.mark.image
    def test_corrupted_base64_data(self):
        """Test handling of corrupted base64 data"""
        # Create valid base64 then corrupt it
        sample_img = Image.new('RGB', (10, 10), color='red')
        valid_encoded = encode_image_to_base64(sample_img)
        
        # Corrupt the data by removing some characters
        corrupted = valid_encoded[:-10] + "CORRUPTED"
        
        result = decode_base64_to_image(corrupted)
        assert result is None


@pytest.mark.integration
@pytest.mark.image
def test_image_processing_workflow():
    """Test complete image processing workflow as used in the app"""
    # Simulate the complete workflow:
    # 1. User uploads image
    # 2. Image gets encoded for storage
    # 3. Image gets encoded for OpenAI API
    # 4. Later, image gets loaded from storage and decoded
    # 5. User continues conversation with same image
    
    # Step 1: Create "uploaded" image
    original_image = Image.new('RGB', (300, 200), color=(100, 150, 200))
    
    # Step 2: Encode for database storage
    stored_base64 = encode_image_to_base64(original_image)
    
    # Step 3: Encode for API (same function)
    api_base64 = encode_image_to_base64(original_image)
    
    # Verify both encodings are identical
    assert stored_base64 == api_base64
    
    # Step 4: Later session - decode from storage
    restored_image = decode_base64_to_image(stored_base64)
    
    # Step 5: Verify restored image is usable
    assert isinstance(restored_image, Image.Image)
    assert restored_image.size == original_image.size
    
    # Step 6: Re-encode for another API call
    reencoded_base64 = encode_image_to_base64(restored_image)
    
    # Verify consistency across multiple encode/decode cycles
    final_image = decode_base64_to_image(reencoded_base64)
    assert final_image.size == original_image.size