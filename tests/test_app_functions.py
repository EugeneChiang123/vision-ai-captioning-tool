import pytest
from unittest.mock import patch, MagicMock, mock_open
import os
from PIL import Image
import tempfile

import sys
sys.path.append('..')

from app import (
    init_openai_client,
    analyze_image_with_openai,
    get_chat_response,
    encode_image_to_base64,
    decode_base64_to_image
)


class TestOpenAIIntegration:
    """Test suite for OpenAI API integration functions"""
    
    @pytest.fixture
    def mock_openai_client(self):
        """Create a mock OpenAI client"""
        client = MagicMock()
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "This is a test response from GPT-4o"
        
        client.chat.completions.create.return_value = mock_response
        
        return client
    
    @pytest.fixture
    def sample_image(self):
        """Create a sample image for testing"""
        return Image.new('RGB', (100, 100), color='blue')
    
    @pytest.mark.unit
    @patch('app.os.getenv')
    @patch('app.openai.OpenAI')
    def test_init_openai_client_success(self, mock_openai, mock_getenv):
        """Test successful OpenAI client initialization"""
        # Mock environment variable
        mock_getenv.return_value = "test_api_key"
        
        # Mock OpenAI client
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        result = init_openai_client()
        
        # Verify client was created with correct API key
        mock_openai.assert_called_once_with(api_key="test_api_key")
        assert result == mock_client
    
    @pytest.mark.unit
    @patch('app.os.getenv')
    @patch('app.st')
    def test_init_openai_client_no_api_key(self, mock_st, mock_getenv):
        """Test OpenAI client initialization without API key"""
        # Mock missing environment variable
        mock_getenv.return_value = None
        
        # Should call st.error and st.stop
        with pytest.raises(SystemExit):
            init_openai_client()
        
        mock_st.error.assert_called_once()
        mock_st.stop.assert_called_once()
    
    @pytest.mark.unit
    def test_analyze_image_with_openai_success(self, mock_openai_client, sample_image):
        """Test successful image analysis"""
        result = analyze_image_with_openai(
            mock_openai_client, 
            sample_image, 
            "Describe this image"
        )
        
        assert result == "This is a test response from GPT-4o"
        
        # Verify the API was called correctly
        mock_openai_client.chat.completions.create.assert_called_once()
        call_args = mock_openai_client.chat.completions.create.call_args
        
        # Check model
        assert call_args[1]['model'] == 'gpt-4o'
        
        # Check message structure
        messages = call_args[1]['messages']
        assert len(messages) == 1
        assert messages[0]['role'] == 'user'
        
        content = messages[0]['content']
        assert len(content) == 2  # Text and image
        assert content[0]['type'] == 'text'
        assert content[0]['text'] == 'Describe this image'
        assert content[1]['type'] == 'image_url'
        assert 'url' in content[1]['image_url']
    
    @pytest.mark.unit
    @patch('app.st')
    def test_analyze_image_with_openai_error(self, mock_st, sample_image):
        """Test image analysis with API error"""
        # Create client that raises an exception
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        result = analyze_image_with_openai(mock_client, sample_image)
        
        assert result is None
        mock_st.error.assert_called_once()
    
    @pytest.mark.unit
    def test_get_chat_response_success(self, mock_openai_client):
        """Test successful chat response"""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]
        
        result = get_chat_response(mock_openai_client, messages)
        
        assert result == "This is a test response from GPT-4o"
        
        # Verify API call
        mock_openai_client.chat.completions.create.assert_called_once()
        call_args = mock_openai_client.chat.completions.create.call_args
        
        assert call_args[1]['model'] == 'gpt-4o'
        assert call_args[1]['messages'] == messages
        assert call_args[1]['max_tokens'] == 1000
    
    @pytest.mark.unit
    @patch('app.st')
    def test_get_chat_response_error(self, mock_st):
        """Test chat response with API error"""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        result = get_chat_response(mock_client, [])
        
        assert result is None
        mock_st.error.assert_called_once()
    
    @pytest.mark.integration
    def test_image_analysis_message_format(self, mock_openai_client, sample_image):
        """Test that image analysis creates properly formatted messages"""
        # Test with default message
        analyze_image_with_openai(mock_openai_client, sample_image)
        
        call_args = mock_openai_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        
        # Should have default analysis prompt
        assert "Describe this image in detail" in messages[0]['content'][0]['text']
        
        # Test with custom message
        mock_openai_client.reset_mock()
        custom_message = "What animals do you see?"
        analyze_image_with_openai(mock_openai_client, sample_image, custom_message)
        
        call_args = mock_openai_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        
        assert messages[0]['content'][0]['text'] == custom_message
    
    @pytest.mark.unit
    def test_image_base64_encoding_in_api_call(self, mock_openai_client, sample_image):
        """Test that images are properly base64 encoded for API calls"""
        analyze_image_with_openai(mock_openai_client, sample_image)
        
        call_args = mock_openai_client.chat.completions.create.call_args
        image_url = call_args[1]['messages'][0]['content'][1]['image_url']['url']
        
        # Should be a data URL with base64 encoding
        assert image_url.startswith('data:image/png;base64,')
        
        # Extract base64 part and verify it's valid
        base64_part = image_url.split(',')[1]
        
        # Should be able to decode the image
        decoded_image = decode_base64_to_image(base64_part)
        assert decoded_image is not None
        assert decoded_image.size == sample_image.size


class TestConfigurationFunctions:
    """Test configuration and utility functions"""
    
    @pytest.mark.unit
    @patch('app.st.set_page_config')
    def test_streamlit_page_config(self, mock_set_page_config):
        """Test Streamlit page configuration"""
        # Import triggers the page config call
        import app
        
        # Verify page config was set (called during import)
        mock_set_page_config.assert_called()
        call_args = mock_set_page_config.call_args[1]
        
        assert call_args['page_title'] == "Vision AI Captioning Tool"
        assert call_args['page_icon'] == "🔍"
        assert call_args['layout'] == "wide"
    
    @pytest.mark.unit
    @patch('app.load_dotenv')
    def test_environment_loading(self, mock_load_dotenv):
        """Test that environment variables are loaded"""
        # Import triggers load_dotenv call
        import app
        
        # Verify dotenv was loaded
        mock_load_dotenv.assert_called()


class TestUtilityFunctions:
    """Test utility and helper functions"""
    
    @pytest.mark.unit
    def test_encode_decode_image_consistency(self):
        """Test that encode/decode functions are consistent"""
        # Create test image
        original = Image.new('RGB', (50, 50), color='green')
        
        # Encode and decode
        encoded = encode_image_to_base64(original)
        decoded = decode_base64_to_image(encoded)
        
        # Verify consistency
        assert decoded.size == original.size
        assert decoded.mode == 'RGB'
    
    @pytest.mark.unit
    def test_error_handling_robustness(self):
        """Test error handling in utility functions"""
        # Test decode with invalid data
        result = decode_base64_to_image("invalid_base64_data")
        assert result is None
        
        # Test decode with None
        result = decode_base64_to_image(None)
        assert result is None
        
        # Test decode with empty string
        result = decode_base64_to_image("")
        assert result is None


class TestMockingIntegration:
    """Test proper mocking for external dependencies"""
    
    @pytest.mark.unit
    @patch('app.st')
    def test_streamlit_mocking(self, mock_st):
        """Test that Streamlit functions can be properly mocked"""
        # Configure mock
        mock_st.error.return_value = None
        mock_st.success.return_value = None
        
        # These should not raise errors when mocked
        mock_st.error("Test error")
        mock_st.success("Test success")
        
        # Verify calls
        mock_st.error.assert_called_with("Test error")
        mock_st.success.assert_called_with("Test success")
    
    @pytest.mark.unit
    @patch('app.openai')
    def test_openai_mocking(self, mock_openai):
        """Test that OpenAI functions can be properly mocked"""
        # Configure mock client
        mock_client = MagicMock()
        mock_openai.OpenAI.return_value = mock_client
        
        # Test client creation
        with patch('app.os.getenv', return_value='test_key'):
            client = init_openai_client()
            assert client == mock_client


@pytest.mark.integration
def test_full_openai_workflow():
    """Test complete OpenAI integration workflow"""
    # Create test image
    test_image = Image.new('RGB', (100, 100), color='purple')
    
    # Mock OpenAI client and response
    with patch('app.openai.OpenAI') as mock_openai_class:
        # Configure mock response
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "I see a purple square image."
        
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client
        
        # Test image analysis workflow
        with patch('app.os.getenv', return_value='test_api_key'):
            # Initialize client
            client = init_openai_client()
            
            # Analyze image
            result = analyze_image_with_openai(client, test_image, "What do you see?")
            
            # Verify result
            assert result == "I see a purple square image."
            
            # Verify API calls
            assert mock_client.chat.completions.create.called
            
            # Test follow-up chat
            messages = [
                {"role": "user", "content": "What do you see?"},
                {"role": "assistant", "content": "I see a purple square image."},
                {"role": "user", "content": "What color is it?"}
            ]
            
            # Mock new response
            mock_response.choices[0].message.content = "The image is purple."
            
            chat_result = get_chat_response(client, messages)
            assert chat_result == "The image is purple."