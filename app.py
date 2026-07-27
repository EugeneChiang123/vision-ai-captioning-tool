import streamlit as st
import openai
from PIL import Image
import base64
import io
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from database import db, save_conversation_history, load_conversation_history, get_session_list

# Load environment variables
load_dotenv()

# Configure page
st.set_page_config(
    page_title="Vision AI Captioning Tool",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize OpenAI client
@st.cache_resource
def init_openai_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("Please set your OPENAI_API_KEY in the .env file")
        st.stop()
    return openai.OpenAI(api_key=api_key)

def encode_image_to_base64(image):
    """Convert PIL image to base64 string for OpenAI API"""
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

def decode_base64_to_image(base64_string):
    """Convert base64 string back to PIL Image"""
    try:
        image_data = base64.b64decode(base64_string)
        image = Image.open(io.BytesIO(image_data))
        return image
    except Exception as e:
        st.error(f"Error decoding image: {str(e)}")
        return None

def detect_image_type(client, image):
    """Detect the type/category of an image using AI"""
    try:
        base64_image = encode_image_to_base64(image)
        
        detection_prompt = """
        Analyze this image and classify it into ONE of these categories:
        
        - fashion: Clothing, accessories, style, fashion items
        - nature: Plants, flowers, landscapes, wildlife, natural scenes
        - architecture: Buildings, interiors, structures, urban scenes
        - art: Paintings, drawings, sculptures, artistic works
        - food: Dishes, ingredients, culinary items, restaurants
        - people: Portraits, groups, human activities, events
        - objects: Everyday items, products, tools, miscellaneous
        - abstract: Abstract patterns, textures, designs
        
        Respond with ONLY the category name (e.g., "fashion", "nature", etc.)
        """
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": detection_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            max_tokens=50
        )
        
        detected_type = response.choices[0].message.content.strip().lower()
        
        # Clean up the response to get just the category
        for category in ['fashion', 'nature', 'architecture', 'art', 'food', 'people', 'objects', 'abstract']:
            if category in detected_type:
                return category
        
        return 'objects'  # Default fallback
        
    except Exception as e:
        st.error(f"Error detecting image type: {str(e)}")
        return 'objects'  # Default fallback

def get_specialized_prompt(image_type, user_message=None):
    """Get specialized analysis prompt based on image type"""
    
    base_prompts = {
        'fashion': {
            'default': """Analyze this fashion item comprehensively:

1. **Style & Design**: Describe the overall style, silhouette, and design elements
2. **Materials & Quality**: Identify fabrics, textures, and construction quality indicators
3. **Color & Pattern**: Analyze the color palette, patterns, and visual appeal
4. **Occasion & Versatility**: What occasions would this suit? How versatile is it?
5. **Trend Analysis**: How does this align with current fashion trends?
6. **Styling Suggestions**: How would you style this piece? What would pair well with it?
7. **Target Audience**: Who would this piece appeal to most?

Provide detailed, specific observations and practical insights.""",
            
            'questions': [
                "What style era does this fashion item represent?",
                "What occasions would this be appropriate for?",
                "How would you style this piece?",
                "What materials and quality indicators do you see?",
                "How does this align with current fashion trends?",
                "What body types would this flatter most?"
            ]
        },
        
        'nature': {
            'default': """Analyze this natural scene comprehensively:

1. **Subject Identification**: Identify plants, animals, or natural features
2. **Environmental Context**: Describe the setting, season, and conditions
3. **Visual Elements**: Analyze colors, textures, lighting, and composition
4. **Mood & Atmosphere**: What feeling or mood does this scene convey?
5. **Seasonal Indicators**: What seasonal elements are visible?
6. **Ecological Details**: Any interesting ecological or natural history aspects?
7. **Photographic Quality**: Composition, lighting, and visual appeal

Provide rich, detailed observations with both scientific and aesthetic insights.""",
            
            'questions': [
                "Can you identify the specific species shown?",
                "What seasonal indicators are present?",
                "What type of environment is this?",
                "How would you describe the lighting and mood?",
                "What makes this scene visually appealing?",
                "Are there any conservation considerations?"
            ]
        },
        
        'architecture': {
            'default': """Analyze this architectural space comprehensively:

1. **Style & Period**: Identify architectural style, period, and influences
2. **Materials & Construction**: Describe building materials and construction methods
3. **Spatial Design**: Analyze layout, proportions, and spatial relationships
4. **Functional Aspects**: What was the original purpose? How is it used?
5. **Design Principles**: What design principles and elements are demonstrated?
6. **Historical Context**: Any historical significance or cultural influences?
7. **Aesthetic Appeal**: Visual impact, composition, and artistic merit

Provide detailed architectural analysis with historical and design insights.""",
            
            'questions': [
                "What architectural period does this represent?",
                "What materials and construction methods are visible?",
                "What was the original function of this space?",
                "What design principles are demonstrated?",
                "How does this reflect its historical context?",
                "What makes this architecturally interesting?"
            ]
        },
        
        'art': {
            'default': """Analyze this artwork comprehensively:

1. **Medium & Technique**: Identify the artistic medium and techniques used
2. **Style & Movement**: Describe the artistic style and any art movements
3. **Composition & Elements**: Analyze visual composition, colors, and forms
4. **Subject & Meaning**: What is depicted? What might it symbolize?
5. **Artistic Merit**: Evaluate the technical skill and artistic quality
6. **Historical Context**: When might this have been created? Any influences?
7. **Emotional Impact**: What feelings or responses does this evoke?

Provide detailed art historical and technical analysis.""",
            
            'questions': [
                "What artistic techniques and medium are used?",
                "What art movement or style does this represent?",
                "What is the subject matter and its significance?",
                "How would you evaluate the technical skill?",
                "What historical period might this represent?",
                "What emotional response does this artwork evoke?"
            ]
        },
        
        'food': {
            'default': """Analyze this food image comprehensively:

1. **Dish Identification**: What is this dish? Any cultural origins?
2. **Ingredients & Preparation**: What ingredients can you identify? How was it prepared?
3. **Presentation & Styling**: Analyze plating, garnishes, and visual appeal
4. **Quality Indicators**: What suggests this is well-prepared or high-quality?
5. **Cultural Context**: What cultural or regional influences are visible?
6. **Sensory Appeal**: How does this appeal to the senses?
7. **Occasion & Setting**: What type of meal or occasion would this suit?

Provide detailed culinary analysis with cultural and sensory insights.""",
            
            'questions': [
                "What is this dish and its cultural origin?",
                "What ingredients and preparation methods do you see?",
                "How would you rate the presentation and styling?",
                "What makes this dish visually appealing?",
                "What type of meal or occasion would this suit?",
                "How does this reflect culinary traditions?"
            ]
        },
        
        'people': {
            'default': """Analyze this people image comprehensively:

1. **Subject Details**: Describe the people, their expressions, and poses
2. **Setting & Context**: What environment or situation are they in?
3. **Emotional State**: What emotions or moods are conveyed?
4. **Cultural Elements**: Any cultural, social, or historical context?
5. **Photographic Quality**: Composition, lighting, and technical aspects
6. **Story & Narrative**: What story or moment does this capture?
7. **Visual Impact**: How does this image engage the viewer?

Provide detailed analysis of both human and photographic elements.""",
            
            'questions': [
                "What emotions or moods are being conveyed?",
                "What story or moment does this capture?",
                "How would you describe the setting and context?",
                "What makes this photograph compelling?",
                "How does the composition enhance the image?",
                "What cultural or social elements are visible?"
            ]
        },
        
        'objects': {
            'default': """Analyze this object comprehensively:

1. **Object Identification**: What is this item? What is its purpose?
2. **Design & Function**: How is it designed? What features does it have?
3. **Materials & Quality**: What materials are used? How well is it made?
4. **Aesthetic Appeal**: Visual design, colors, and style
5. **Practical Use**: How would this be used? Who would use it?
6. **Value & Quality**: What suggests this is high or low quality?
7. **Context & Relevance**: Where would this be found? Any significance?

Provide detailed analysis of both functional and aesthetic aspects.""",
            
            'questions': [
                "What is this object and its primary purpose?",
                "How would you evaluate the design and quality?",
                "What materials and features are most notable?",
                "How practical and user-friendly is this design?",
                "What makes this object visually appealing?",
                "Where and how would this typically be used?"
            ]
        },
        
        'abstract': {
            'default': """Analyze this abstract image comprehensively:

1. **Visual Elements**: Describe colors, shapes, lines, and textures
2. **Composition**: Analyze the arrangement and balance of elements
3. **Mood & Emotion**: What feelings or atmosphere does this convey?
4. **Pattern Recognition**: Any recurring motifs or visual rhythms?
5. **Artistic Intent**: What might the creator be trying to express?
6. **Visual Impact**: How does this engage and affect the viewer?
7. **Abstract Concepts**: What ideas or concepts might this represent?

Provide detailed analysis of abstract visual elements and their impact.""",
            
            'questions': [
                "What visual elements and patterns do you notice?",
                "What mood or emotion does this convey?",
                "How would you describe the composition and balance?",
                "What might the creator be trying to express?",
                "How does this abstract image affect you?",
                "What concepts or ideas might this represent?"
            ]
        }
    }
    
    # If user provided a specific message, use it; otherwise use default
    if user_message and user_message.strip():
        return {
            'prompt': user_message,
            'questions': base_prompts.get(image_type, base_prompts['objects'])['questions']
        }
    
    return base_prompts.get(image_type, base_prompts['objects'])

def analyze_image_with_openai(client, image, user_message=None):
    """Send image to OpenAI GPT-4 Vision for intelligent analysis"""
    try:
        # First, detect the image type
        image_type = detect_image_type(client, image)
        
        # Get specialized prompt and questions
        analysis_data = get_specialized_prompt(image_type, user_message)
        specialized_prompt = analysis_data['prompt']
        targeted_questions = analysis_data['questions']
        
        base64_image = encode_image_to_base64(image)
        
        # Create enhanced prompt with image type context
        enhanced_prompt = f"""
        Image Type: {image_type.title()}
        
        {specialized_prompt}
        
        Please provide a comprehensive, detailed analysis that demonstrates deep understanding of {image_type} elements and characteristics.
        """
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": enhanced_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1500
        )
        
        analysis_result = response.choices[0].message.content
        
        # Return both the analysis and the targeted questions
        return {
            'analysis': analysis_result,
            'image_type': image_type,
            'targeted_questions': targeted_questions
        }
        
    except Exception as e:
        st.error(f"Error analyzing image: {str(e)}")
        return None

def get_chat_response(client, messages):
    """Get response from OpenAI for text-only chat"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=1000
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"Error getting chat response: {str(e)}")
        return None



# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "uploaded_image" not in st.session_state:
    st.session_state.uploaded_image = None
if "image_analyzed" not in st.session_state:
    st.session_state.image_analyzed = False
if "session_id" not in st.session_state:
    st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
if "auto_save" not in st.session_state:
    st.session_state.auto_save = True

# Main app
def main():
    st.title("🔍 Vision AI Captioning Tool")
    st.markdown("Upload an image and chat with AI about what it sees!")
    
    # Initialize OpenAI client
    client = init_openai_client()
    
    # Sidebar for image upload and settings
    with st.sidebar:
        # Database Migration (run once)
        if "migration_done" not in st.session_state:
            with st.spinner("Migrating conversations to database..."):
                db.migrate_from_json()
            st.session_state.migration_done = True
        
        # Session Management
        st.header("💾 Session Management")
        
        # Current session info
        st.write(f"**Current Session:** {st.session_state.session_id}")
        st.write(f"**Messages:** {len(st.session_state.messages)}")
        
        # Database stats
        with st.expander("📊 Database Stats"):
            stats = db.get_database_stats()
            if stats:
                st.metric("Total Sessions", stats.get("sessions", 0))
                st.metric("Total Messages", stats.get("messages", 0))
                st.metric("Images Analyzed", stats.get("image_messages", 0))
                st.metric("Database Size", f"{stats.get('db_size_mb', 0)} MB")
        
        # Auto-save toggle
        st.session_state.auto_save = st.checkbox("Auto-save conversations", value=st.session_state.auto_save)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save Session"):
                if save_conversation_history(st.session_state.messages, st.session_state.session_id):
                    st.success("Session saved!")
                    
        with col2:
            if st.button("🆕 New Session"):
                # Save current session if auto-save is enabled
                if st.session_state.auto_save and st.session_state.messages:
                    save_conversation_history(st.session_state.messages, st.session_state.session_id)
                
                # Start new session
                st.session_state.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
                st.session_state.messages = []
                st.session_state.uploaded_image = None
                st.session_state.image_analyzed = False
                st.rerun()
        
        # Load previous sessions
        sessions = get_session_list()
        if sessions:
            st.subheader("📂 Previous Sessions")
            
            selected_session = st.selectbox(
                "Choose a session to load:",
                options=[""] + [s["id"] for s in sessions],
                format_func=lambda x: f"{x} ({next((s['message_count'] for s in sessions if s['id'] == x), 0)} messages)" if x else "Select a session..."
            )
            
            if selected_session and selected_session != st.session_state.session_id:
                if st.button("📂 Load Selected Session"):
                    # Save current session if auto-save is enabled
                    if st.session_state.auto_save and st.session_state.messages:
                        save_conversation_history(st.session_state.messages, st.session_state.session_id)
                    
                    # Load selected session
                    loaded_messages = load_conversation_history(selected_session)
                    st.session_state.messages = loaded_messages
                    st.session_state.session_id = selected_session
                    
                    # Restore the most recent image if available
                    restored_image = None
                    for message in reversed(loaded_messages):  # Check from newest to oldest
                        if message.get("image_data"):
                            restored_image = decode_base64_to_image(message["image_data"])
                            break
                    
                    if restored_image:
                        st.session_state.uploaded_image = restored_image
                        st.session_state.image_analyzed = True
                    else:
                        st.session_state.uploaded_image = None
                        st.session_state.image_analyzed = False
                    
                    st.success(f"Loaded session {selected_session}")
                    st.rerun()
        
        # Search functionality
        with st.expander("🔍 Search Messages"):
            search_query = st.text_input("Search conversations:", placeholder="Enter keywords...")
            if search_query:
                results = db.search_messages(search_query, limit=10)
                if results:
                    st.write(f"Found {len(results)} messages:")
                    for result in results:
                        with st.container():
                            st.write(f"**{result['session_title']}** ({result['role']})")
                            st.write(f"*{result['timestamp']}*")
                            # Truncate long content
                            content = result['content']
                            if len(content) > 100:
                                content = content[:100] + "..."
                            st.write(content)
                            
                            # Button to load this session
                            if st.button(f"Load Session", key=f"load_{result['session_id']}_{hash(result['content'])}"):
                                # Save current session if auto-save is enabled
                                if st.session_state.auto_save and st.session_state.messages:
                                    save_conversation_history(st.session_state.messages, st.session_state.session_id)
                                
                                # Load the session containing this message
                                loaded_messages = load_conversation_history(result['session_id'])
                                st.session_state.messages = loaded_messages
                                st.session_state.session_id = result['session_id']
                                
                                # Restore the most recent image if available
                                restored_image = None
                                for message in reversed(loaded_messages):  # Check from newest to oldest
                                    if message.get("image_data"):
                                        restored_image = decode_base64_to_image(message["image_data"])
                                        break
                                
                                if restored_image:
                                    st.session_state.uploaded_image = restored_image
                                    st.session_state.image_analyzed = True
                                else:
                                    st.session_state.uploaded_image = None
                                    st.session_state.image_analyzed = False
                                
                                st.success(f"Loaded session {result['session_id']}")
                                st.rerun()
                            
                            st.divider()
                else:
                    st.info("No messages found matching your search.")
        
        st.divider()
        
        st.header("📤 Image Upload")
        
        uploaded_file = st.file_uploader(
            "Choose an image file",
            type=['png', 'jpg', 'jpeg', 'gif', 'bmp'],
            help="Upload an image to analyze"
        )
        
        if uploaded_file is not None:
            # Load and display image
            image = Image.open(uploaded_file)
            st.session_state.uploaded_image = image
            
            # Display image in sidebar
            st.image(image, caption="Uploaded Image", use_column_width=True)
            
            # Image info
            st.write(f"**Size:** {image.size[0]} x {image.size[1]} pixels")
            st.write(f"**Mode:** {image.mode}")
            
            # Auto-analyze button
            if st.button("🔍 Analyze Image", type="primary"):
                with st.spinner("Analyzing image..."):
                    analysis = analyze_image_with_openai(
                        client, 
                        image, 
                        "Provide a detailed, multi-sentence description of this image. Include objects, people, settings, colors, mood, and any interesting details you notice."
                    )
                    
                    if analysis:
                        # Save image data for persistence
                        image_data = encode_image_to_base64(image)
                        
                        # Extract analysis content and metadata
                        analysis_content = analysis.get('analysis', str(analysis))
                        image_type = analysis.get('image_type', 'unknown')
                        targeted_questions = analysis.get('targeted_questions', [])
                        
                        # Add to chat history with image data
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": f"**Image Analysis ({image_type.title()})**\n\n{analysis_content}",
                            "image_data": image_data,
                            "image_type": image_type,
                            "targeted_questions": targeted_questions
                        })
                        st.session_state.image_analyzed = True
                        
                        # Store current image type for targeted questions
                        st.session_state.current_image_type = image_type
                        st.session_state.current_targeted_questions = targeted_questions
                        
                        # Auto-save conversation if enabled (now includes image data)
                        if st.session_state.auto_save:
                            save_conversation_history(st.session_state.messages, st.session_state.session_id)
                        
                        st.success(f"Image analyzed as {image_type.title()}! Check the chat and try the targeted questions below.")
        
        # Clear conversation button
        if st.button("🗑️ Clear Conversation"):
            # Save current session if auto-save is enabled before clearing
            if st.session_state.auto_save and st.session_state.messages:
                save_conversation_history(st.session_state.messages, st.session_state.session_id)
            
            st.session_state.messages = []
            st.session_state.image_analyzed = False
            st.rerun()
    
    # Main chat interface
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("💬 Chat")
        
        # Display chat messages
        chat_container = st.container()
        with chat_container:
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask about the image or upload one first..."):
            if st.session_state.uploaded_image is None:
                st.warning("Please upload an image first!")
            else:
                # Add user message to chat
                st.session_state.messages.append({"role": "user", "content": prompt})
                
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                # Get AI response
                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        # If this is a question about the image, include image context
                        if "image" in prompt.lower() or "picture" in prompt.lower() or "photo" in prompt.lower():
                            response = analyze_image_with_openai(
                                client, 
                                st.session_state.uploaded_image, 
                                prompt
                            )
                        else:
                            # For general conversation, use the conversation history
                            messages_for_api = [
                                {"role": msg["role"], "content": msg["content"]} 
                                for msg in st.session_state.messages
                            ]
                            response = get_chat_response(client, messages_for_api)
                        
                        if response:
                            # Handle both new dict format and old string format
                            if isinstance(response, dict) and 'analysis' in response:
                                # New format with analysis and metadata
                                analysis_content = response['analysis']
                                image_type = response.get('image_type', 'unknown')
                                targeted_questions = response.get('targeted_questions', [])
                                
                                # Update session state with new metadata
                                st.session_state.current_image_type = image_type
                                st.session_state.current_targeted_questions = targeted_questions
                                
                                st.markdown(analysis_content)
                                
                                # Store message with metadata
                                assistant_message = {
                                    "role": "assistant", 
                                    "content": analysis_content,
                                    "image_type": image_type,
                                    "targeted_questions": targeted_questions
                                }
                            else:
                                # Old format - just string content
                                analysis_content = str(response)
                                st.markdown(analysis_content)
                                
                                assistant_message = {
                                    "role": "assistant", 
                                    "content": analysis_content
                                }
                            
                            # If we have an uploaded image, include its data for context preservation
                            if st.session_state.uploaded_image:
                                assistant_message["image_data"] = encode_image_to_base64(st.session_state.uploaded_image)
                            
                            st.session_state.messages.append(assistant_message)
                            
                            # Auto-save conversation if enabled
                            if st.session_state.auto_save:
                                save_conversation_history(st.session_state.messages, st.session_state.session_id)
    
    with col2:
        if st.session_state.uploaded_image:
            st.header("🖼️ Current Image")
            st.image(st.session_state.uploaded_image, use_column_width=True)
        else:
            st.header("📤 Upload an Image")
            st.info("Use the sidebar to upload an image to get started!")
        
        # Quick actions
        if st.session_state.uploaded_image and st.session_state.image_analyzed:
            st.header("🎯 Targeted Questions")
            
            # Show image type info
            if hasattr(st.session_state, 'current_image_type') and st.session_state.current_image_type:
                st.info(f"**Detected Type:** {st.session_state.current_image_type.title()}")
            
            # Get targeted questions for current image
            if hasattr(st.session_state, 'current_targeted_questions') and st.session_state.current_targeted_questions:
                targeted_questions = st.session_state.current_targeted_questions
            else:
                # Fallback to generic questions if no targeted ones available
                targeted_questions = [
                    "What colors are prominent in this image?",
                    "What is the mood or atmosphere?",
                    "What objects can you identify?",
                    "What's happening in this scene?",
                    "How would you describe the composition?"
                ]
            
            # Display targeted questions in columns for better layout
            cols = st.columns(2)
            for i, question in enumerate(targeted_questions):
                col = cols[i % 2]
                if col.button(question, key=f"targeted_{hash(question)}", use_container_width=True):
                    # Add question to chat
                    st.session_state.messages.append({"role": "user", "content": question})
                    
                    # Get response using the same image context
                    response = analyze_image_with_openai(
                        client, 
                        st.session_state.uploaded_image, 
                        question
                    )
                    
                    if response:
                        # Extract just the analysis content for display
                        analysis_content = response.get('analysis', str(response))
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": analysis_content
                        })
                        
                        # Auto-save if enabled
                        if st.session_state.auto_save:
                            save_conversation_history(st.session_state.messages, st.session_state.session_id)
                    
                    st.rerun()
            
            # Add a custom question input
            st.divider()
            custom_question = st.text_input(
                "Ask your own question:",
                placeholder="Type a custom question about this image...",
                key="custom_question_input"
            )
            
            if st.button("Ask Custom Question", key="ask_custom"):
                if custom_question.strip():
                    # Add question to chat
                    st.session_state.messages.append({"role": "user", "content": custom_question})
                    
                    # Get response
                    response = analyze_image_with_openai(
                        client, 
                        st.session_state.uploaded_image, 
                        custom_question
                    )
                    
                    if response:
                        # Extract just the analysis content for display
                        if isinstance(response, dict) and 'analysis' in response:
                            analysis_content = response['analysis']
                        else:
                            analysis_content = str(response)
                        
                        st.session_state.messages.append({
                            "role": "assistant", 
                            "content": analysis_content
                        })
                        
                        # Auto-save if enabled
                        if st.session_state.auto_save:
                            save_conversation_history(st.session_state.messages, st.session_state.session_id)
                    
                    st.rerun()

if __name__ == "__main__":
    main() 