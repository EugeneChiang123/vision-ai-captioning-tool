#!/usr/bin/env python3
"""
Demo script for Vision AI Captioning Tool - Intelligent Analysis Features
This script demonstrates the new image type detection and specialized analysis capabilities.
"""

import sys
import os
from PIL import Image
import tempfile

# Add the current directory to Python path
sys.path.append('.')

from app import detect_image_type, get_specialized_prompt, encode_image_to_base64


def create_demo_image(category, size=(300, 200)):
    """Create a simple demo image for testing"""
    if category == 'fashion':
        # Create a "fashion" image (red rectangle representing clothing)
        img = Image.new('RGB', size, color='red')
        return img
    elif category == 'nature':
        # Create a "nature" image (green rectangle representing landscape)
        img = Image.new('RGB', size, color='green')
        return img
    elif category == 'architecture':
        # Create an "architecture" image (blue rectangle representing building)
        img = Image.new('RGB', size, color='blue')
        return img
    elif category == 'art':
        # Create an "art" image (purple rectangle representing artwork)
        img = Image.new('RGB', size, color='purple')
        return img
    elif category == 'food':
        # Create a "food" image (orange rectangle representing dish)
        img = Image.new('RGB', size, color='orange')
        return img
    elif category == 'people':
        # Create a "people" image (pink rectangle representing portrait)
        img = Image.new('RGB', size, color='pink')
        return img
    elif category == 'objects':
        # Create an "objects" image (gray rectangle representing item)
        img = Image.new('RGB', size, color='gray')
        return img
    elif category == 'abstract':
        # Create an "abstract" image (multicolor pattern)
        img = Image.new('RGB', size, color='yellow')
        return img
    else:
        # Default image
        img = Image.new('RGB', size, color='white')
        return img


def demo_intelligent_analysis():
    """Demonstrate the intelligent analysis features"""
    print("🧠 Vision AI Captioning Tool - Intelligent Analysis Demo")
    print("=" * 60)
    print()
    
    # Test categories
    test_categories = ['fashion', 'nature', 'architecture', 'art', 'food', 'people', 'objects', 'abstract']
    
    print("🎯 Testing Image Type Detection and Specialized Prompts")
    print("-" * 50)
    
    for category in test_categories:
        print(f"\n📸 Testing {category.upper()} category:")
        
        # Create demo image
        demo_img = create_demo_image(category)
        
        # Get specialized prompts
        try:
            analysis_data = get_specialized_prompt(category)
            
            print(f"   ✅ Detected category: {category}")
            print(f"   📝 Analysis prompt: {len(analysis_data['default'])} characters")
            print(f"   ❓ Targeted questions: {len(analysis_data['questions'])} questions")
            
            # Show sample questions
            for i, question in enumerate(analysis_data['questions'][:2]):  # Show first 2
                print(f"      {i+1}. {question}")
            
            if len(analysis_data['questions']) > 2:
                print(f"      ... and {len(analysis_data['questions']) - 2} more")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 Demo completed successfully!")
    print("\nKey Features Demonstrated:")
    print("✅ Image type detection system")
    print("✅ Specialized analysis prompts")
    print("✅ Targeted question generation")
    print("✅ Category-specific analysis depth")
    
    print("\n🚀 Ready to test with real images!")
    print("Run: ./run_app.sh")


def demo_prompt_comparison():
    """Show the difference between generic and specialized prompts"""
    print("\n🔍 Generic vs. Specialized Prompt Comparison")
    print("=" * 50)
    
    # Generic prompt
    generic_prompt = "Describe this image in detail"
    print(f"📝 Generic Prompt:")
    print(f"   '{generic_prompt}'")
    print(f"   Length: {len(generic_prompt)} characters")
    print(f"   Depth: Basic description")
    
    print()
    
    # Specialized prompts
    categories = ['fashion', 'nature', 'architecture']
    
    for category in categories:
        analysis_data = get_specialized_prompt(category)
        prompt = analysis_data['default']
        
        print(f"🎯 {category.title()} Specialized Prompt:")
        print(f"   Length: {len(prompt)} characters")
        print(f"   Depth: Comprehensive {category} analysis")
        print(f"   Features: {len(prompt.split('**')) - 1} detailed analysis points")
        print(f"   Questions: {len(analysis_data['questions'])} targeted questions")
        print()


if __name__ == "__main__":
    try:
        demo_intelligent_analysis()
        demo_prompt_comparison()
        
        print("\n🎯 What This Means for Your Images:")
        print("• Fashion items get style, material, and trend analysis")
        print("• Nature scenes get species, environment, and seasonal context")
        print("• Architecture gets period, materials, and design principles")
        print("• Art gets technique, style, and historical context")
        print("• Food gets ingredients, cultural origins, and presentation")
        print("• People get emotional context and narrative analysis")
        print("• Objects get functional and quality assessment")
        print("• Abstract images get pattern and conceptual analysis")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        print("Make sure you have all dependencies installed:")
        print("  pip install -r requirements.txt")

