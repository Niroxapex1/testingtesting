from openai import OpenAI
from django.conf import settings
import os
import json
from dotenv import load_dotenv
import speech_recognition as sr
from pydub import AudioSegment
import whisper

load_dotenv()
def configure_openai():
    """Configure and return an OpenAI client with the appropriate API settings"""
    client = OpenAI(
        api_key=os.getenv("OPENAI_APIKEY"),
        base_url=os.getenv("OPENAI_API_BASE_URL"),
    )
    return client

client = configure_openai()

def analyze_content_type(content):
    """
    Analyze content and automatically detect the most appropriate content type
    (vocabulary, grammar, writing, listening, conversation)
    """
    prompt = f"""
    Analyze the following content and determine the most appropriate content type.
    Choose from: 'Vocabulary', 'Grammar', 'Writing', 'Listening', 'Conversation'
    
    Consider:
    1. Content structure and format
    2. Language elements present
    3. Learning objectives
    4. Exercise types
    5. Any provided context hints (marked with 'Content Context/Hint:')
    
    If a context hint is provided, give it significant weight in determining the content type,
    but still validate it against the actual content.
    
    {content}
    
    Return ONLY the content type as a single string, with first letter capitalized.
    """
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a language education expert. Analyze content to determine its primary instructional purpose."},
            {"role": "user", "content": prompt}
        ]
    )
    
    return response.choices[0].message.content.strip()

def analyze_vocabulary_content(content):
    """
    Analyze content and extract vocabulary items with their meanings and example sentences in Persian
    """
    prompt = f"""
    محتوای زیر را تحلیل کنید و واژگان را استخراج کنید.
    برای هر کلمه، موارد زیر را ارائه دهید:
    1. کلمه (Word)
    2. معنی در زبان فارسی (Meaning in Persian)
    3. یک جمله مثال (Example sentence in English)
    4. راهنمای آوانویسی با استفاده از IPA (Pronunciation guide using IPA)

    پاسخ را به صورت JSON object با آرایه 'vocabulary' که حاوی اشیاء با فیلدهای 'word', 'meaning', 'example', 'pronunciation' است، ارائه دهید.

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "شما یک دستیار آموزشی زبان هستید که تخصصی در آموزش واژگان و آوانویسی دارید. تمام توضیحات و پاسخ‌ها باید به زبان فارسی باشند."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_writing_prompt(content):
    """
    Generate writing prompts and evaluation criteria from content
    """
    prompt = f"""
    Create writing exercise materials from this content:
    {content}
    
    Include:
    1. Writing prompts
    2. Example responses
    3. Evaluation criteria
    4. Common mistakes to watch for
    5. Vocabulary suggestions
    
    Format as JSON object with sections for:
    - prompts: Array of writing tasks
    - examples: Sample responses
    - criteria: Evaluation points
    - guidelines: Writing tips
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a writing instructor focusing on clear communication and proper structure."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )
    
    return response.choices[0].message.content

def evaluate_writing(text, criteria):
    """
    Evaluate a writing submission based on given criteria in Persian
    """
    prompt = f"""
    بر اساس معیارهای زیر، این متن نوشتاری را ارزیابی کنید:
    {criteria}

    متن برای ارزیابی:
    {text}

    موارد زیر را ارائه دهید:
    1. امتیازات (0-100) برای گرامر، واژگان، ساختار
    2. بازخورد خاص برای هر زمینه
    3. مثال‌هایی از کاربرد خوب
    4. پیشنهادهای بهبود به زبان فارسی
    5. ارزیابی کلی به زبان فارسی

    پاسخ را به صورت JSON object با بخش‌های امتیازات و بازخورد ارائه دهید.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "شما یک کارشناس ارزیابی نوشتن هستید. بازخورد سازنده و کامل ارائه دهید. تمام پاسخ‌ها باید به زبان فارسی باشد و آموزنده برای دانش آموزان ایرانی."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def generate_listening_questions(audio_transcript):
    """
    Generate comprehension questions from audio transcript
    """
    prompt = f"""
    Create listening comprehension questions for this transcript:
    {audio_transcript}

    Include:
    1. Multiple choice questions
    2. True/False statements
    3. Fill-in-the-blank exercises
    4. Short answer questions
    5. Main idea questions

    Format as JSON object with question arrays and answer key.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a listening comprehension expert. Create clear, focused questions."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )
    
    return response.choices[0].message.content

def analyze_conversation(content):
    """
    Analyze conversation content and create practice materials
    """
    prompt = f"""
    Analyze this conversation content and create:
    1. Key phrases and expressions
    2. Cultural context notes
    3. Alternative responses
    4. Practice scenarios
    5. Common mistakes to avoid

    Format as JSON with sections for:
    - phrases: Important expressions
    - context: Cultural/situational notes
    - variations: Alternative ways to express ideas
    - practice: Guided conversation exercises
    
    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a conversation skills instructor focusing on natural dialogue."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )
    
    return response.choices[0].message.content

def evaluate_pronunciation(audio_file, text):
    """
    Evaluate pronunciation using speech recognition and AI analysis with Persian feedback
    """
    # Convert audio to wav if needed
    audio = AudioSegment.from_file(audio_file)
    audio.export("temp.wav", format="wav")

    # Use whisper for initial transcription
    model = whisper.load_model("base")
    result = model.transcribe("temp.wav")
    transcribed_text = result["text"]

    # Compare with expected text and get detailed feedback
    prompt = f"""
    دقت آوانویسی کاربر را تحلیل کنید:
    متن مورد انتظار: {text}
    متن بازشناسی شده: {transcribed_text}

    موارد زیر را ارائه دهید:
    1. امتیاز دقت کلمه به کلمه (Word-by-word accuracy score)
    2. مشکلات خاص آوانویسی (Specific pronunciation issues)
    3. مقایسه با IPA در صورت نیاز (IPA comparison where relevant)
    4. پیشنهادهای بهبود به زبان فارسی (Improvement suggestions in Persian)
    5. امتیاز کلی (0-100) (Overall score)

    پاسخ را به صورت JSON با امتیازات و بازخورد ارائه دهید.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "شما یک کارشناس آوانویسی هستید که بازخورد جزئی و عملی ارائه می‌دهید. تمام پاسخ‌ها باید به زبان فارسی باشد و برای دانش آموزان ایرانی آموزنده باشد."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    os.remove("temp.wav")  # Clean up
    return response.choices[0].message.content

def analyze_grammar_content(content):
    """
    Analyze content and extract grammar concepts with explanations and examples in Persian
    """
    prompt = f"""
    محتوای زیر را تحلیل کنید و مفاهیم گرامری مناسب برای تمرینات آموزشی استخراج کنید.
    برای هر مفهوم، موارد زیر را ارائه دهید:
    1. قانون یا الگوی گرامری (Grammar rule or pattern)
    2. توضیحات واضح به زبان فارسی (Clear explanation in Persian)
    3. چند مثال از کاربرد صحیح (Multiple examples showing correct usage)
    4. اشتباهات رایج که باید از آنها اجتناب کرد (Common mistakes to avoid)
    5. تمرین‌های عملی با پاسخ صحیح (Practice exercises with answers)

    پاسخ را به صورت JSON object با دو آرایه اصلی ارائه دهید:
    1. 'trainings': آرایه‌ای از اشیاء آموزشی، هر کدام با 'concept', 'explanation', 'examples', 'common_mistakes'
    2. 'questions': آرایه‌ای از سوالات تمرینی، هر کدام با 'text', 'answer', 'type'

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "شما یک دستیار آموزشی زبان هستید که تخصصی در آموزش گرامر دارید. تمام توضیحات باید به زبان فارسی باشد و برای دانش آموزان قابل فهم باشد."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_writing_content(content):
    """
    Generate writing prompts, examples, and evaluation criteria from content in Persian
    """
    prompt = f"""
    از محتوای زیر، مواد تمرینی نوشتن ایجاد کنید:
    {content}

    موارد زیر را شامل شود:
    1. نکات راهنما برای نوشتن (Writing prompts in Persian)
    2. نمونه پاسخ‌ها (Example responses)
    3. معیارهای ارزیابی (Evaluation criteria)
    4. اشتباهات رایج برای مراقبت (Common mistakes to watch for)
    5. پیشنهاد واژگان (Vocabulary suggestions)

    پاسخ را به صورت JSON object با موارد زیر ارائه دهید:
    - 'trainings': آرایه‌ای از اشیاء آموزشی برای محتوای تخته سیاه، هر کدام با 'prompt', 'example', 'guidelines' (به فارسی)
    - 'questions': آرایه‌ای از سوالات ارزیابی، هر کدام با 'text', 'answer' (برای تمرین)

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "شما یک مدرس نوشتن هستید که بر ارتباط واضح و ساختار مناسب تمرکز دارد. تمام نکات و راهنمایی‌ها باید به زبان فارسی باشد."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_listening_content():
    """
    Analyze audio file and generate comprehension questions
    (Note: This function requires the audio transcript to be extracted first)
    """
    # This should be called after getting transcript
    # For now, return placeholder - actual transcription needs to be done in the model
    return json.dumps({
        "trainings": [],
        "questions": [
            {"text": "What did you hear in the audio?", "answer": "Sample answer"}
        ]
    })

def analyze_conversation_content(content):
    """
    Analyze conversation content and create practice materials
    """
    prompt = f"""
    Analyze this conversation content and create practice materials.
    Include:
    1. Key phrases and expressions for training
    2. Alternative responses/examples for practice
    3. Cultural/situational context
    4. Common mistakes to avoid

    Format as JSON with:
    - 'trainings': Array of dialogue segments, each with 'text', 'context', 'vocabulary', 'pronunciation_notes'
    - 'questions': Array of practice questions, each with 'text', 'answer'

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a conversation skills instructor focusing on natural dialogue."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_reading_content(content):
    """
    Analyze content for reading comprehension exercises
    """
    prompt = f"""
    Create reading comprehension materials from this content.
    Break the content into logical passages and create comprehension questions.

    For each passage, provide:
    - Main idea questions
    - Detail questions
    - Inference questions
    - Vocabulary questions

    Include explanations for correct answers to help students learn.

    Format as JSON with:
    - 'trainings': Array of passage objects, each with 'passage', 'title', 'key_points'
    - 'questions': Array of comprehension questions, each with:
        - 'text': question text
        - 'answer': correct answer
        - 'type': multiple_choice, true_false, fill_blank, open_ended
        - 'options': array for multiple choice (null otherwise)
        - 'explanation': detailed explanation for why the answer is correct

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a reading comprehension expert. Create diverse questions that test different reading skills and provide detailed feedback."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_questions_content(content):
    """
    Analyze content and generate questions (Question part type)
    """
    prompt = f"""
    Based on this content, generate suitable questions for assessment.
    Include various types: open-ended, multiple choice, true/false, fill-in-the-blank.

    For each question, provide:
    - Detailed explanations WHY the answer is correct (to show when student gets it wrong)
    - For multiple choice: 4 options, clearly indicate the correct one
    - For true/false: explain the reasoning
    - For fill-in-the-blank: provide context clues

    Format as JSON with:
    - 'questions': Array of question objects, each with:
        - 'text': question text
        - 'answer': correct answer
        - 'type': multiple_choice, true_false, fill_blank, open_ended
        - 'options': array for multiple choice (null otherwise)
        - 'explanation': detailed explanation for why the answer is correct

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an assessment expert. Create diverse question types with detailed explanations to help students learn from their mistakes."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_vocabulary_exercise_content(content):
    """
    Analyze content for vocabulary exercises - words displayed, questions based on them
    """
    prompt = f"""
    From this content, extract vocabulary and create exercises.
    Display several words to the user, then ask questions where the answer is one or more of those words.

    Format as JSON with:
    - 'display_words': Array of word objects with 'word', 'meaning' if available
    - 'questions': Array of exercises, each with 'question_text', 'correct_answers' (array), 'type' ('multiple_choice', 'fill_blank')

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a vocabulary teaching expert. Create engaging exercises that reinforce word knowledge."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def analyze_pronunciation_content(content):
    """
    Analyze content for word pronunciation practice
    """
    prompt = f"""
    From this content, extract words and create pronunciation teaching materials.
    Include explanations in Persian about pronunciation rules.

    Format as JSON with:
    - 'trainings': Array of teaching content, each with 'word', 'persian_explanation', 'pronunciation_rule', 'example'
    - 'questions': Array of practice questions, each with 'text', 'expected_answer'

    Content: {content}
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a pronunciation expert. Provide clear explanations that bridge English and Persian phonetic systems."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def create_vocabulary_questions(words_data):
    """
    Create questions based on vocabulary items
    """
    prompt = f"""
    Create vocabulary practice questions for these words:
    {words_data}

    Include:
    1. Multiple choice definition questions
    2. Fill-in-the-blank sentences
    3. Word usage questions
    4. Pronunciation-focused questions
    5. Context-based questions

    Format as JSON array with:
    - question_text
    - question_type
    - options (for multiple choice)
    - correct_answer
    - explanation
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a language teaching assistant specializing in vocabulary assessment."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content

def evaluate_conversation_response(user_input, context, expected_responses=None):
    """
    Evaluate user's conversation response and provide feedback
    """
    prompt = f"""
    Evaluate this conversation response:
    Context: {context}
    User response: {user_input}
    Expected responses: {expected_responses if expected_responses else 'Any appropriate response'}

    Provide:
    1. Naturalness score (0-100)
    2. Grammar accuracy score (0-100)
    3. Vocabulary usage score (0-100)
    4. Appropriateness score (0-100)
    5. Specific feedback on each aspect
    6. Suggested improvements
    7. Alternative phrases

    Format as JSON with scores and detailed feedback.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a conversation evaluation expert. Focus on both accuracy and naturalness."},
            {"role": "user", "content": prompt}
        ],
        response_format={ "type": "json_object" }
    )

    return response.choices[0].message.content
