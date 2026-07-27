import pytest
import tempfile
import os
import json
from unittest.mock import patch, MagicMock
from PIL import Image
from datetime import datetime

import sys
sys.path.append('..')

from database import ConversationDB
from app import encode_image_to_base64, decode_base64_to_image, analyze_image_with_openai


class TestEndToEndWorkflows:
    """Test complete end-to-end workflows"""
    
    @pytest.fixture
    def temp_db(self):
        """Create temporary database for integration tests"""
        fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        db = ConversationDB(db_path)
        
        yield db
        
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)
    
    @pytest.fixture
    def mock_openai_responses(self):
        """Create mock OpenAI responses for testing"""
        responses = {
            "image_analysis": "This image shows a beautiful red rose in full bloom. The petals are vibrant and the stem is green with small thorns.",
            "follow_up_1": "The rose appears to be a hybrid tea rose variety, known for its classic shape and fragrance.",
            "follow_up_2": "The image was likely taken in natural daylight, which brings out the vibrant red color of the petals."
        }
        return responses
    
    @pytest.fixture
    def sample_conversation_image(self):
        """Create a sample image for conversation testing"""
        return Image.new('RGB', (300, 200), color='red')
    
    @pytest.mark.integration
    def test_complete_image_conversation_workflow(self, temp_db, mock_openai_responses, sample_conversation_image):
        """Test complete workflow: upload image -> analyze -> ask questions -> save -> load"""
        
        # Mock OpenAI client
        with patch('app.openai.OpenAI') as mock_openai_class:
            mock_client = MagicMock()
            mock_openai_class.return_value = mock_client
            
            # Configure responses
            response_queue = [
                mock_openai_responses["image_analysis"],
                mock_openai_responses["follow_up_1"],
                mock_openai_responses["follow_up_2"]
            ]
            
            def mock_create_response(*args, **kwargs):
                mock_response = MagicMock()
                mock_response.choices = [MagicMock()]
                mock_response.choices[0].message.content = response_queue.pop(0)
                return mock_response
            
            mock_client.chat.completions.create.side_effect = mock_create_response
            
            session_id = f"integration_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Step 1: Analyze image
            with patch('app.os.getenv', return_value='test_api_key'):
                analysis_result = analyze_image_with_openai(
                    mock_client, 
                    sample_conversation_image,
                    "Provide a detailed analysis of this image"
                )
            
            assert analysis_result == mock_openai_responses["image_analysis"]
            
            # Step 2: Save initial analysis to database
            image_data = encode_image_to_base64(sample_conversation_image)
            temp_db.create_session(session_id, "Rose Analysis Session")
            temp_db.add_message(
                session_id, 
                "assistant", 
                f"**Image Analysis:**\n\n{analysis_result}",
                image_data=image_data
            )
            
            # Step 3: Add follow-up questions and responses
            temp_db.add_message(session_id, "user", "What type of rose is this?")
            
            # Simulate follow-up analysis (would use same image context)
            follow_up_1 = analyze_image_with_openai(
                mock_client,
                sample_conversation_image,
                "What type of rose is this?"
            )
            
            temp_db.add_message(
                session_id, 
                "assistant", 
                follow_up_1,
                image_data=image_data
            )
            
            # Another follow-up
            temp_db.add_message(session_id, "user", "What kind of lighting was used?")
            
            follow_up_2 = analyze_image_with_openai(
                mock_client,
                sample_conversation_image,
                "What kind of lighting was used in this photo?"
            )
            
            temp_db.add_message(
                session_id,
                "assistant",
                follow_up_2,
                image_data=image_data
            )
            
            # Step 4: Verify conversation was saved correctly
            messages = temp_db.get_session_messages(session_id)
            assert len(messages) == 5  # Initial analysis + 2 Q&A pairs
            
            # Verify image data is preserved in messages with images
            assert messages[0]['image_data'] == image_data
            assert messages[2]['image_data'] == image_data
            assert messages[4]['image_data'] == image_data
            
            # Step 5: Test session loading workflow
            sessions = temp_db.get_sessions()
            assert len(sessions) == 1
            assert sessions[0]['id'] == session_id
            assert sessions[0]['message_count'] == 5
            
            # Step 6: Test image restoration from database
            restored_messages = temp_db.get_session_messages(session_id)
            
            # Find the most recent message with image data
            restored_image_data = None
            for message in reversed(restored_messages):
                if message.get('image_data'):
                    restored_image_data = message['image_data']
                    break
            
            assert restored_image_data is not None
            
            # Decode and verify image
            restored_image = decode_base64_to_image(restored_image_data)
            assert restored_image is not None
            assert restored_image.size == sample_conversation_image.size
            
            # Step 7: Test search functionality
            search_results = temp_db.search_messages("rose")
            assert len(search_results) >= 2  # Should find multiple mentions of "rose"
            
            # Step 8: Test that we can continue the conversation with restored image
            # This simulates loading a session and asking more questions
            with patch('app.os.getenv', return_value='test_api_key'):
                # Add one more response to the queue
                mock_client.chat.completions.create.side_effect = lambda *args, **kwargs: MagicMock(
                    choices=[MagicMock(message=MagicMock(content="The rose looks very healthy and well-maintained."))]
                )
                
                continued_response = analyze_image_with_openai(
                    mock_client,
                    restored_image,  # Using restored image
                    "Does this rose look healthy?"
                )
                
                assert "healthy" in continued_response
    
    @pytest.mark.integration
    def test_session_management_workflow(self, temp_db):
        """Test complete session management workflow"""
        # Create multiple sessions
        session_ids = []
        for i in range(3):
            session_id = f"session_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            session_ids.append(session_id)
            
            temp_db.create_session(session_id, f"Test Session {i}")
            
            # Add different numbers of messages to each session
            for j in range(i + 1):
                temp_db.add_message(session_id, "user", f"Message {j} in session {i}")
                temp_db.add_message(session_id, "assistant", f"Response {j} in session {i}")
        
        # Test session listing
        sessions = temp_db.get_sessions()
        assert len(sessions) == 3
        
        # Verify sessions are ordered by update time (most recent first)
        # Session 2 should be first (was created/updated last)
        assert sessions[0]['message_count'] == 6  # 3 Q&A pairs
        assert sessions[1]['message_count'] == 4  # 2 Q&A pairs
        assert sessions[2]['message_count'] == 2  # 1 Q&A pair
        
        # Test session deletion
        temp_db.delete_session(session_ids[1])
        
        remaining_sessions = temp_db.get_sessions()
        assert len(remaining_sessions) == 2
        
        # Verify deleted session's messages are also gone
        deleted_messages = temp_db.get_session_messages(session_ids[1])
        assert len(deleted_messages) == 0
    
    @pytest.mark.integration
    def test_image_persistence_across_sessions(self, temp_db):
        """Test that images persist correctly across multiple sessions"""
        # Create different colored images for different sessions
        images = [
            Image.new('RGB', (100, 100), color='red'),
            Image.new('RGB', (150, 150), color='green'),
            Image.new('RGB', (200, 200), color='blue')
        ]
        
        session_ids = []
        
        # Create sessions with different images
        for i, image in enumerate(images):
            session_id = f"image_session_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            session_ids.append(session_id)
            
            temp_db.create_session(session_id, f"Image Session {i}")
            
            # Add image analysis message
            image_data = encode_image_to_base64(image)
            temp_db.add_message(
                session_id,
                "assistant", 
                f"This is a {['red', 'green', 'blue'][i]} square image.",
                image_data=image_data
            )
            
            # Add follow-up without image
            temp_db.add_message(session_id, "user", "What color is it?")
            temp_db.add_message(
                session_id,
                "assistant",
                f"The image is {['red', 'green', 'blue'][i]}."
            )
        
        # Test that each session preserves its correct image
        for i, session_id in enumerate(session_ids):
            messages = temp_db.get_session_messages(session_id)
            
            # Find message with image data
            image_message = None
            for msg in messages:
                if msg.get('image_data'):
                    image_message = msg
                    break
            
            assert image_message is not None
            
            # Restore and verify image
            restored_image = decode_base64_to_image(image_message['image_data'])
            assert restored_image.size == images[i].size
            
            # Verify image content by checking a pixel
            expected_colors = [(255, 0, 0), (0, 128, 0), (0, 0, 255)]
            assert restored_image.getpixel((50, 50)) == expected_colors[i]
    
    @pytest.mark.integration
    def test_json_migration_workflow(self, temp_db):
        """Test migration from JSON files to SQLite database"""
        # Create temporary directory with JSON files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test JSON conversations
            json_conversations = [
                {
                    "session_id": "json_session_1",
                    "timestamp": "2024-01-01T10:00:00",
                    "messages": [
                        {"role": "user", "content": "Hello"},
                        {"role": "assistant", "content": "Hi there!"},
                        {"role": "user", "content": "How are you?"},
                        {"role": "assistant", "content": "I'm doing well, thank you!"}
                    ]
                },
                {
                    "session_id": "json_session_2", 
                    "timestamp": "2024-01-02T10:00:00",
                    "messages": [
                        {"role": "user", "content": "Can you help me?"},
                        {"role": "assistant", "content": "Of course! What do you need help with?"}
                    ]
                }
            ]
            
            # Write JSON files
            for i, conv_data in enumerate(json_conversations):
                filename = f"session_{conv_data['session_id']}.json"
                filepath = os.path.join(temp_dir, filename)
                
                with open(filepath, 'w') as f:
                    json.dump(conv_data, f)
            
            # Test migration
            result = temp_db.migrate_from_json(temp_dir)
            assert result is True
            
            # Verify migrated data
            sessions = temp_db.get_sessions()
            assert len(sessions) == 2
            
            # Check session 1
            session1_messages = temp_db.get_session_messages("json_session_1")
            assert len(session1_messages) == 4
            assert session1_messages[0]['content'] == "Hello"
            assert session1_messages[-1]['content'] == "I'm doing well, thank you!"
            
            # Check session 2
            session2_messages = temp_db.get_session_messages("json_session_2")
            assert len(session2_messages) == 2
            assert session2_messages[0]['content'] == "Can you help me?"
    
    @pytest.mark.slow
    @pytest.mark.integration
    def test_large_conversation_performance(self, temp_db):
        """Test performance with large conversations"""
        session_id = f"large_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create large conversation (100 message pairs)
        temp_db.create_session(session_id, "Large Conversation Test")
        
        for i in range(100):
            temp_db.add_message(session_id, "user", f"Question {i}: What is {i} + {i}?")
            temp_db.add_message(session_id, "assistant", f"Answer {i}: {i} + {i} = {i * 2}")
        
        # Test retrieval performance
        import time
        
        start_time = time.time()
        messages = temp_db.get_session_messages(session_id)
        retrieval_time = time.time() - start_time
        
        # Should retrieve 200 messages quickly (less than 1 second)
        assert len(messages) == 200
        assert retrieval_time < 1.0
        
        # Test search performance
        start_time = time.time()
        search_results = temp_db.search_messages("Question", limit=50)
        search_time = time.time() - start_time
        
        # Should find many results quickly
        assert len(search_results) >= 50
        assert search_time < 1.0
        
        # Test database stats
        stats = temp_db.get_database_stats()
        assert stats['sessions'] == 1
        assert stats['messages'] == 200


@pytest.mark.integration
def test_full_app_simulation():
    """Simulate complete app usage workflow"""
    # Create temporary database
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        db = ConversationDB(db_path)
        
        # Simulate user session 1: Image analysis
        session1_id = "app_sim_session_1"
        test_image = Image.new('RGB', (400, 300), color=(100, 150, 200))
        
        # Mock OpenAI responses
        with patch('app.openai.OpenAI') as mock_openai_class:
            mock_client = MagicMock()
            mock_openai_class.return_value = mock_client
            
            # Configure analysis response
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = "This image shows a light blue rectangular area, possibly representing a sky or water surface."
            mock_client.chat.completions.create.return_value = mock_response
            
            # User uploads image and requests analysis
            with patch('app.os.getenv', return_value='test_api_key'):
                analysis = analyze_image_with_openai(
                    mock_client,
                    test_image,
                    "Provide a detailed, multi-sentence description of this image."
                )
            
            # Save analysis with image data
            image_data = encode_image_to_base64(test_image)
            db.create_session(session1_id, "Image Analysis Session")
            db.add_message(
                session1_id,
                "assistant",
                f"**Image Analysis:**\n\n{analysis}",
                image_data=image_data
            )
            
            # User asks follow-up questions
            follow_up_questions = [
                "What color is prominent in this image?",
                "What might this represent?",
                "Is this a photograph or digital art?"
            ]
            
            follow_up_responses = [
                "The prominent color is light blue, which dominates the entire image.",
                "This could represent a clear sky, calm water, or an abstract background.",
                "This appears to be a digitally created image rather than a photograph."
            ]
            
            for question, response in zip(follow_up_questions, follow_up_responses):
                # User asks question
                db.add_message(session1_id, "user", question)
                
                # Mock AI response
                mock_response.choices[0].message.content = response
                
                # AI responds (would normally call OpenAI again)
                db.add_message(
                    session1_id,
                    "assistant", 
                    response,
                    image_data=image_data
                )
        
        # Simulate user session 2: Loading previous session
        # User loads session 1
        loaded_messages = db.get_session_messages(session1_id)
        assert len(loaded_messages) == 7  # 1 analysis + 3 Q&A pairs
        
        # Restore image from loaded session
        restored_image_data = None
        for message in reversed(loaded_messages):
            if message.get('image_data'):
                restored_image_data = message['image_data']
                break
        
        assert restored_image_data is not None
        restored_image = decode_base64_to_image(restored_image_data)
        assert restored_image.size == test_image.size
        
        # User continues conversation with restored image
        db.add_message(session1_id, "user", "Can you see any texture in this image?")
        db.add_message(
            session1_id,
            "assistant",
            "The image appears to have a smooth, uniform texture without visible grain or patterns.",
            image_data=restored_image_data
        )
        
        # Simulate user session 3: Search functionality
        search_results = db.search_messages("blue")
        assert len(search_results) >= 2  # Should find mentions of "blue"
        
        # Verify search results contain expected session
        found_session = any(result['session_id'] == session1_id for result in search_results)
        assert found_session
        
        # Final verification
        final_stats = db.get_database_stats()
        assert final_stats['sessions'] == 1
        assert final_stats['messages'] == 9  # 7 + 2 additional
        assert final_stats['image_messages'] >= 4  # Messages with image data
        
    finally:
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)