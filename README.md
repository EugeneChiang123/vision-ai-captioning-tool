# 🔍 Vision AI Captioning Tool

A powerful web application that combines image analysis with conversational AI. Upload any image and get detailed descriptions, then chat with AI about what it sees!

## ✨ Features

- **🖼️ Image Upload & Analysis**: Upload images in various formats (PNG, JPG, JPEG, GIF, BMP)
- **🧠 Intelligent Image Type Detection**: Automatically detects fashion, nature, architecture, art, food, people, objects, and abstract images
- **🎯 Targeted Analysis**: Specialized prompts and questions based on detected image type
- **🤖 AI-Powered Descriptions**: Get comprehensive, domain-specific analysis using OpenAI's GPT-4o
- **💬 Interactive Chat**: Ask follow-up questions about your images with context-aware responses
- **💾 Persistent Sessions**: Conversation history saved between sessions with full image context
- **🔍 Smart Questions**: AI-generated targeted questions specific to your image type
- **📱 Responsive Design**: Clean, modern interface that works on all devices

## 🛠️ Technology Stack

- **Backend**: Python
- **Frontend**: Streamlit
- **AI Model**: OpenAI GPT-4o API
- **Image Processing**: Pillow (PIL)
- **Data Storage**: JSON files for conversation history

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenAI API key with GPT-4o access

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd vision-ai-captioning-tool
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your OpenAI API key**
   ```bash
   # Copy the environment template
   cp env_template.txt .env
   
   # Edit .env and add your API key
   # Replace 'your_openai_api_key_here' with your actual OpenAI API key
   ```

4. **Run the application**
   ```bash
   streamlit run app.py
   ```

5. **Open your browser**
   - The app will automatically open at `http://localhost:8501`

## 🎯 How to Use

### Basic Usage

1. **Upload an Image**: Use the sidebar to upload an image file
2. **Analyze**: Click "🔍 Analyze Image" to get an initial description
3. **Chat**: Use the chat interface to ask questions about the image
4. **Quick Questions**: Try the pre-built questions for common queries

### Session Management

- **Auto-Save**: Conversations are automatically saved (can be toggled)
- **New Session**: Start fresh conversations anytime
- **Load Previous**: Access your conversation history
- **Manual Save**: Save your current session manually

### Intelligent Analysis by Image Type

The app automatically detects your image type and provides specialized analysis:

**👗 Fashion Images**
- Style era identification and trend analysis
- Material quality and construction details
- Occasion suitability and styling suggestions
- Target audience and body type recommendations

**🌿 Nature Images** 
- Species identification and environmental context
- Seasonal indicators and lighting analysis
- Ecological details and conservation considerations
- Composition and visual appeal assessment

**🏛️ Architecture Images**
- Style period and historical influences
- Materials and construction methods
- Spatial design and functional analysis
- Design principles and aesthetic evaluation

**🎨 Art Images**
- Medium, technique, and style identification
- Art movement classification and historical context
- Composition analysis and artistic merit
- Emotional impact and symbolic meaning

**🍽️ Food Images**
- Dish identification and cultural origins
- Ingredients and preparation methods
- Presentation quality and styling
- Cultural context and sensory appeal

**👥 People Images**
- Subject details and emotional expressions
- Setting context and cultural elements
- Story narrative and photographic quality
- Visual impact and viewer engagement

**🔧 Object Images**
- Purpose identification and design analysis
- Material quality and feature assessment
- Practical use and user experience
- Aesthetic appeal and value indicators

**✨ Abstract Images**
- Visual element analysis and pattern recognition
- Composition balance and artistic intent
- Mood conveyance and emotional impact
- Conceptual representation and symbolism

## 📁 Project Structure

```
vision-ai-captioning-tool/
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── env_template.txt      # Environment variables template
├── README.md             # This file
└── conversations/        # Saved conversation history (auto-created)
    ├── session_20240101_120000.json
    └── session_20240101_130000.json
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with:

```env
OPENAI_API_KEY=your_actual_api_key_here
```

### Image Limits

- **Supported Formats**: PNG, JPG, JPEG, GIF, BMP
- **Size Limits**: No enforced limits (uses OpenAI's default limits)
- **Processing**: Images are automatically converted to base64 for API calls

## 🔧 Troubleshooting

### Common Issues

1. **"Please set your OPENAI_API_KEY"**
   - Make sure you've created a `.env` file
   - Verify your API key is correct
   - Ensure no extra spaces or quotes around the key

2. **"Error analyzing image"**
   - Check your internet connection
   - Verify your OpenAI API key has GPT-4o access
   - Ensure you have sufficient API credits

3. **Image upload not working**
   - Check file format is supported
   - Try a smaller image size
   - Ensure file isn't corrupted

### Performance Tips

- **Large Images**: The app automatically handles image resizing
- **Long Conversations**: Older messages are included in context
- **Storage**: Conversation files are stored locally in JSON format

## 🎨 Customization

### Adding New Quick Questions

Edit the `quick_questions` list in `app.py`:

```python
quick_questions = [
    "Your custom question here",
    "Another custom question",
    # ... existing questions
]
```

### Changing AI Behavior

Modify the initial analysis prompt in the `analyze_image_with_openai` function:

```python
"Your custom analysis prompt here. Include specific instructions..."
```

## 📝 API Usage

The app uses the following OpenAI API endpoints:

- **GPT-4o**: For both image analysis and general conversation (unified model)

## 🔐 Privacy & Security

- **Local Storage**: All conversations are stored locally on your machine
- **API Calls**: Images and text are sent to OpenAI's API
- **No Cloud Storage**: No data is stored on external servers (except OpenAI's processing)

## 🚧 Future Enhancements

- [ ] Support for multiple image uploads
- [ ] Export conversations to different formats
- [ ] Image editing capabilities
- [ ] Batch processing mode
- [ ] Custom AI model integration
- [ ] Cloud storage options
- [ ] Advanced computer vision pre-processing
- [ ] Multi-language support
- [ ] Image comparison analysis
- [ ] Style transfer and artistic filters

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📜 License

This project is open source. Feel free to use and modify as needed.

## 🆘 Support

If you encounter any issues or have questions:

1. Check the troubleshooting section above
2. Review the OpenAI API documentation
3. Create an issue in the repository

---

**Happy analyzing! 🎉**
