import streamlit as st
import openai
import json
import time
from datetime import datetime
import random

# Configure Streamlit page
st.set_page_config(
    page_title="DeepQuiz",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize session state
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'current_question' not in st.session_state:
    st.session_state.current_question = 0
if 'score' not in st.session_state:
    st.session_state.score = 0
if 'questions' not in st.session_state:
    st.session_state.questions = []
if 'user_answers' not in st.session_state:
    st.session_state.user_answers = []
if 'quiz_started' not in st.session_state:
    st.session_state.quiz_started = False
if 'selected_category' not in st.session_state:
    st.session_state.selected_category = None
if 'high_scores' not in st.session_state:
    st.session_state.high_scores = {}
if 'api_key' not in st.session_state:
    st.session_state.api_key = ""
if 'player_name' not in st.session_state:
    st.session_state.player_name = ""
if 'custom_category' not in st.session_state:
    st.session_state.custom_category = ""
if 'show_custom_input' not in st.session_state:
    st.session_state.show_custom_input = False

# Quiz categories
CATEGORIES = {
    "General Knowledge": "general trivia questions covering various topics",
    "Science": "questions about physics, chemistry, biology, and earth sciences",
    "History": "questions about world history, historical events, and figures",
    "Geography": "questions about countries, capitals, landmarks, and world geography",
    "Sports": "questions about various sports, athletes, and sporting events",
    "Technology": "questions about computers, software, gadgets, and modern technology",
    "Movies & TV": "questions about films, television shows, actors, and entertainment",
    "Music": "questions about musicians, songs, albums, and music history"
}

def setup_deepseek_client(api_key):
    """Setup OpenAI client for DeepSeek API"""
    client = openai.OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )
    return client

def generate_quiz_questions(category, num_questions=10, api_key="", is_custom=False):
    """Generate quiz questions using DeepSeek LLM"""
    if not api_key:
        st.error("Please enter your DeepSeek API key to generate questions.")
        return []
    
    try:
        client = setup_deepseek_client(api_key)
        
        if is_custom:
            # For custom categories, use the category name directly
            category_description = f"questions about {category}"
        else:
            # For predefined categories, use the description
            category_description = CATEGORIES[category]
        
        prompt = f"""Generate {num_questions} multiple choice quiz questions about {category_description}.
        
        Format the response as a JSON array where each question has this structure:
        {{
            "question": "The question text",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct_answer": 0,
            "explanation": "Brief explanation of the correct answer"
        }}
        
        Make sure the questions are:
        - Engaging and interesting
        - Appropriate difficulty level
        - Factually accurate
        - Have 4 distinct options with only one correct answer
        
        Return only the JSON array, no additional text."""
        
        with st.spinner(f"Generating {num_questions} {category} questions..."):
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "You are a quiz question generator. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8
            )
            
            questions_text = response.choices[0].message.content.strip()
            # Clean up the response to ensure it's valid JSON
            if questions_text.startswith("```json"):
                questions_text = questions_text[7:-3]
            elif questions_text.startswith("```"):
                questions_text = questions_text[3:-3]
            
            questions = json.loads(questions_text)
            
            # Shuffle the answer options to randomize correct answer positions
            for question in questions:
                if 'options' in question and 'correct_answer' in question:
                    # Get the correct answer text before shuffling
                    correct_answer_text = question['options'][question['correct_answer']]
                    
                    # Create a list of (option, is_correct) pairs
                    options_with_flags = [(option, i == question['correct_answer']) 
                                        for i, option in enumerate(question['options'])]
                    
                    # Shuffle the options
                    random.shuffle(options_with_flags)
                    
                    # Update the question with shuffled options and new correct answer index
                    question['options'] = [option for option, _ in options_with_flags]
                    question['correct_answer'] = next(i for i, (_, is_correct) in enumerate(options_with_flags) if is_correct)
            
            return questions
            
    except Exception as e:
        st.error(f"Error generating questions: {str(e)}")
        return []

def save_high_score(category, score, total_questions, player_name):
    """Save high score to session state"""
    if category not in st.session_state.high_scores:
        st.session_state.high_scores[category] = []
    
    score_entry = {
        "name": player_name,
        "score": score,
        "total": total_questions,
        "percentage": round((score / total_questions) * 100, 1),
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    
    st.session_state.high_scores[category].append(score_entry)
    # Keep only top 10 scores per category
    st.session_state.high_scores[category].sort(key=lambda x: x["percentage"], reverse=True)
    st.session_state.high_scores[category] = st.session_state.high_scores[category][:10]

def show_home_page():
    """Display the home page"""
    st.markdown("""
    <div style='text-align: center; padding: 2rem;'>
        <h1 style='font-size: 3.5rem; color: #FF6B6B; margin-bottom: 1rem;'>🧠 DeepQuiz</h1>
        <p style='font-size: 1.5rem; color: #666; margin-bottom: 2rem;'>Test your knowledge with AI-generated questions!</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        # API Key input
        st.markdown("### 🔑 Setup")
        api_key = st.text_input(
            "Enter your DeepSeek API Key:",
            type="password",
            value=st.session_state.api_key,
            help="Get your API key from https://platform.deepseek.com"
        )
        st.session_state.api_key = api_key
        
        # Player name input
        player_name = st.text_input(
            "Enter your name:",
            value=st.session_state.player_name,
            placeholder="Your Name"
        )
        st.session_state.player_name = player_name
        
        st.markdown("### 🎮 Ready to Play?")
        
        if st.button("🚀 Start Quiz", disabled=not api_key or not player_name, use_container_width=True):
            st.session_state.page = 'category'
            st.rerun()
        
        if not api_key:
            st.warning("Please enter your DeepSeek API key to continue.")
        if not player_name:
            st.warning("Please enter your name to continue.")
        
        # High Scores section
        if st.session_state.high_scores:
            st.markdown("### 🏆 High Scores")
            for category, scores in st.session_state.high_scores.items():
                if scores:
                    st.markdown(f"**{category}**")
                    for i, score in enumerate(scores[:3], 1):
                        st.write(f"{i}. {score['name']} - {score['score']}/{score['total']} ({score['percentage']}%)")

def show_category_page():
    """Display the category selection page"""
    st.markdown("""
    <div style='text-align: center; padding: 1rem;'>
        <h1 style='color: #4ECDC4;'>📚 Choose Your Category</h1>
        <p style='color: #666;'>Select a topic for your quiz questions</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Predefined categories section
    st.markdown("### 🎯 Predefined Categories")
    
    # Create a grid of category buttons
    cols = st.columns(2)
    categories_list = list(CATEGORIES.keys())
    
    for i, category in enumerate(categories_list):
        with cols[i % 2]:
            if st.button(
                f"🎯 {category}",
                key=f"cat_{category}",
                use_container_width=True,
                help=CATEGORIES[category]
            ):
                st.session_state.selected_category = category
                st.session_state.show_custom_input = False
                st.session_state.page = 'game'
                st.rerun()
    
    st.markdown("---")
    
    # Custom category section
    st.markdown("### ✨ Custom Category")
    st.markdown("Want to quiz yourself on a specific topic? Create your own category!")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        custom_category = st.text_input(
            "Enter your custom category:",
            value=st.session_state.custom_category,
            placeholder="e.g., Marvel Superheroes, Cooking Techniques, Anime, Cryptocurrency...",
            help="Be specific for better questions! Examples: 'Python Programming', 'Medieval History', 'Jazz Music'"
        )
        st.session_state.custom_category = custom_category
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # Add some spacing
        if st.button(
            "🚀 Start Custom Quiz",
            disabled=not custom_category.strip(),
            use_container_width=True
        ):
            st.session_state.selected_category = custom_category.strip()
            st.session_state.show_custom_input = False
            st.session_state.page = 'game'
            st.rerun()
    
    if not custom_category.strip() and st.session_state.custom_category == "":
        st.info("💡 **Tip:** Try categories like 'World War II', 'Machine Learning', 'Harry Potter', 'Basketball', or any topic you're passionate about!")
    
    # Back button
    st.markdown("---")
    if st.button("← Back to Home"):
        st.session_state.page = 'home'
        st.session_state.show_custom_input = False
        st.rerun()

def show_game_page():
    """Display the main game page"""
    category = st.session_state.selected_category
    
    # Generate questions if not already done
    if not st.session_state.questions and not st.session_state.quiz_started:
        # Check if it's a custom category
        is_custom = category not in CATEGORIES
        
        st.session_state.questions = generate_quiz_questions(
            category, 
            10, 
            st.session_state.api_key, 
            is_custom=is_custom
        )
        
        if not st.session_state.questions:
            st.session_state.page = 'category'
            st.rerun()
            return
        st.session_state.quiz_started = True
        st.session_state.current_question = 0
        st.session_state.score = 0
        st.session_state.user_answers = []
    
    questions = st.session_state.questions
    current_q = st.session_state.current_question
    
    # Check if quiz is completed first
    if current_q >= len(questions):
        show_results()
        return
    
    # Progress bar
    progress = (current_q + 1) / len(questions)
    st.progress(progress, text=f"Question {current_q + 1} of {len(questions)}")
    
    # Quiz header
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        st.metric("Score", f"{st.session_state.score}/{current_q}")
    with col2:
        # Add emoji based on category type
        if category in CATEGORIES:
            st.markdown(f"### 📖 {category}")
        else:
            st.markdown(f"### ✨ {category}")  # Custom category gets special emoji
    with col3:
        st.metric("Player", st.session_state.player_name)
    
    # Check if quiz is completed
    if current_q >= len(questions):
        show_results()
        return
    
    # Current question
    question_data = questions[current_q]
    st.markdown(f"## Question {current_q + 1}")
    st.markdown(f"### {question_data['question']}")
    
    # Answer options
    user_answer = st.radio(
        "Select your answer:",
        options=range(len(question_data['options'])),
        format_func=lambda x: f"{chr(65 + x)}. {question_data['options'][x]}",
        key=f"q_{current_q}"
    )
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("Submit Answer", use_container_width=True):
            # Save answer
            st.session_state.user_answers.append(user_answer)
            
            # Check if correct
            if user_answer == question_data['correct_answer']:
                st.session_state.score += 1
                st.success("Correct! 🎉")
            else:
                correct_option = chr(65 + question_data['correct_answer'])
                st.error(f"Incorrect. The correct answer was {correct_option}.")
            
            # Show explanation
            st.info(f"**Explanation:** {question_data['explanation']}")
            
            # Move to next question
            st.session_state.current_question += 1
            
            # Auto-advance after 3 seconds
            time.sleep(2)
            st.rerun()
    
    with col2:
        if st.button("Quit Quiz", use_container_width=True):
            st.session_state.page = 'home'
            reset_quiz()
            st.rerun()

def show_results():
    """Display quiz results"""
    score = st.session_state.score
    total = len(st.session_state.questions)
    percentage = round((score / total) * 100, 1)
    
    # Save high score
    save_high_score(
        st.session_state.selected_category,
        score,
        total,
        st.session_state.player_name
    )
    
    st.markdown("""
    <div style='text-align: center; padding: 2rem;'>
        <h1 style='color: #FF6B6B;'>🎊 Quiz Complete!</h1>
    </div>
    """, unsafe_allow_html=True)
    
    # Results display
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 📊 Your Results")
        
        # Score metrics
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        with metric_col1:
            st.metric("Score", f"{score}/{total}")
        with metric_col2:
            st.metric("Percentage", f"{percentage}%")
        with metric_col3:
            if percentage >= 90:
                grade = "A+"
                emoji = "🌟"
            elif percentage >= 80:
                grade = "A"
                emoji = "🎉"
            elif percentage >= 70:
                grade = "B"
                emoji = "👏"
            elif percentage >= 60:
                grade = "C"
                emoji = "👍"
            else:
                grade = "D"
                emoji = "💪"
            st.metric("Grade", f"{grade} {emoji}")
        
        # Performance message
        if percentage >= 90:
            st.success("Outstanding performance! You're a true expert! 🌟")
        elif percentage >= 80:
            st.success("Great job! You really know your stuff! 🎉")
        elif percentage >= 70:
            st.info("Good work! You have solid knowledge! 👏")
        elif percentage >= 60:
            st.info("Not bad! Keep learning and improving! 👍")
        else:
            st.warning("Keep studying! Practice makes perfect! 💪")
        
        st.markdown("---")
        
        # Action buttons
        button_col1, button_col2 = st.columns(2)
        
        with button_col1:
            if st.button("🔄 Play Again", use_container_width=True):
                reset_quiz()
                st.session_state.page = 'category'
                st.rerun()
        
        with button_col2:
            if st.button("🏠 Home", use_container_width=True):
                reset_quiz()
                st.session_state.page = 'home'
                st.rerun()

def reset_quiz():
    """Reset quiz state"""
    st.session_state.current_question = 0
    st.session_state.score = 0
    st.session_state.questions = []
    st.session_state.user_answers = []
    st.session_state.quiz_started = False
    st.session_state.selected_category = None

# Custom CSS
st.markdown("""
<style>
    .stButton > button {
        height: 3em;
        font-size: 16px;
        font-weight: bold;
        border-radius: 10px;
        border: none;
        transition: all 0.3s;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    }
    
    .stProgress .st-bo {
        background-color: #FF6B6B;
    }
    
    .metric-container {
        background: linear-gradient(45deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Main app logic
def main():
    if st.session_state.page == 'home':
        show_home_page()
    elif st.session_state.page == 'category':
        show_category_page()
    elif st.session_state.page == 'game':
        show_game_page()

if __name__ == "__main__":
    main()
