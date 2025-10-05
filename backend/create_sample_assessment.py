#!/usr/bin/env python
"""
Script to create sample assessment questions for testing the level determination system
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.assessment.models import AssessmentQuestion
from apps.account.models import CustomUser

def create_sample_assessment_questions():
    """Create sample assessment questions for testing"""

    # Sample questions for different skill categories and difficulty levels
    sample_questions = [
        # Beginner Level Questions
        {
            'question_text': 'What is your name?',
            'question_type': 'open_ended',
            'skill_category': 'mixed',
            'target_level': 'all',
            'correct_answer': 'Any name is acceptable',
            'explanation': 'This is a basic introduction question.',
            'difficulty': 1,
            'points': 1,
        },
        {
            'question_text': 'Where are you from?',
            'question_type': 'open_ended',
            'skill_category': 'mixed',
            'target_level': 'all',
            'correct_answer': 'Any place name is acceptable',
            'explanation': 'This is a basic personal information question.',
            'difficulty': 1,
            'points': 1,
        },
        {
            'question_text': 'I _____ a student. (am/is/are)',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'beginner',
            'options': ['am', 'is', 'are', 'be'],
            'correct_answer': 'am',
            'explanation': 'The correct form is "am" for first person singular with "I".',
            'difficulty': 1,
            'points': 1,
        },
        {
            'question_text': 'She _____ to school every day. (go/goes/going)',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'beginner',
            'options': ['go', 'goes', 'going', 'went'],
            'correct_answer': 'goes',
            'explanation': 'We add "es" to verbs ending in "o" for third person singular.',
            'difficulty': 2,
            'points': 1,
        },
        {
            'question_text': 'Complete the sentence: "They _____ playing football."',
            'question_type': 'fill_blank',
            'skill_category': 'grammar',
            'target_level': 'beginner',
            'correct_answer': 'are',
            'explanation': 'We use "are" for plural subjects in present continuous.',
            'difficulty': 2,
            'points': 1,
        },

        # Intermediate Level Questions
        {
            'question_text': 'If I _____ rich, I would travel the world. (was/were/be/am)',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'intermediate',
            'options': ['was', 'were', 'be', 'am'],
            'correct_answer': 'were',
            'explanation': 'We use "were" for hypothetical situations in the past subjunctive.',
            'difficulty': 3,
            'points': 2,
        },
        {
            'question_text': 'Choose the correct preposition: "She is afraid _____ spiders."',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'intermediate',
            'options': ['of', 'from', 'with', 'about'],
            'correct_answer': 'of',
            'explanation': '"Afraid of" is the correct preposition for fears.',
            'difficulty': 3,
            'points': 2,
        },
        {
            'question_text': 'What does "break a leg" mean?',
            'question_type': 'multiple_choice',
            'skill_category': 'vocabulary',
            'target_level': 'intermediate',
            'options': ['Hurt your leg', 'Good luck', 'Take a rest', 'Run fast'],
            'correct_answer': 'Good luck',
            'explanation': '"Break a leg" is an idiomatic expression meaning "good luck".',
            'difficulty': 3,
            'points': 2,
        },
        {
            'question_text': 'Complete the idiom: "It\'s raining cats and _____.',
            'question_type': 'fill_blank',
            'skill_category': 'vocabulary',
            'target_level': 'intermediate',
            'correct_answer': 'dogs',
            'explanation': 'The idiom is "raining cats and dogs" meaning heavy rain.',
            'difficulty': 3,
            'points': 2,
        },

        # Advanced Level Questions
        {
            'question_text': 'The CEO announced that the company _____ acquired by a larger corporation. (had been/has been/was)',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'advanced',
            'options': ['had been', 'has been', 'was', 'is'],
            'correct_answer': 'had been',
            'explanation': 'Past perfect passive is used for actions completed before another past action.',
            'difficulty': 4,
            'points': 3,
        },
        {
            'question_text': 'Choose the most appropriate word: "The scientist\'s _____ research has revolutionized the field."',
            'question_type': 'multiple_choice',
            'skill_category': 'vocabulary',
            'target_level': 'advanced',
            'options': ['groundbreaking', 'ground breaking', 'ground-broken', 'ground broke'],
            'correct_answer': 'groundbreaking',
            'explanation': '"Groundbreaking" is the correct compound adjective meaning innovative.',
            'difficulty': 4,
            'points': 3,
        },
        {
            'question_text': 'What does "quid pro quo" mean?',
            'question_type': 'multiple_choice',
            'skill_category': 'vocabulary',
            'target_level': 'advanced',
            'options': ['Something for nothing', 'This for that', 'All or nothing', 'Fair exchange'],
            'correct_answer': 'This for that',
            'explanation': '"Quid pro quo" is Latin for "this for that" meaning mutual exchange.',
            'difficulty': 5,
            'points': 3,
        },

        # Listening Comprehension Questions
        {
            'question_text': 'Listen to the audio: What time does the train leave?',
            'question_type': 'listening',
            'skill_category': 'listening',
            'target_level': 'all',
            'correct_answer': '3:30 PM',
            'explanation': 'The audio clearly states the departure time as 3:30 PM.',
            'difficulty': 2,
            'points': 2,
        },
        {
            'question_text': 'Listen to the conversation: Where are they planning to go?',
            'question_type': 'listening',
            'skill_category': 'listening',
            'target_level': 'intermediate',
            'correct_answer': 'movie theater',
            'explanation': 'They discuss going to see a film at the cinema.',
            'difficulty': 3,
            'points': 2,
        },

        # Reading Comprehension Questions
        {
            'question_text': 'Read the passage: "The invention of the telephone revolutionized communication..." What was the main impact?',
            'question_type': 'reading',
            'skill_category': 'reading',
            'target_level': 'all',
            'correct_answer': 'revolutionized communication',
            'explanation': 'The passage states that the telephone revolutionized communication.',
            'difficulty': 2,
            'points': 2,
        },
        {
            'question_text': 'Read the text and choose the best title: "Despite facing numerous obstacles..."',
            'question_type': 'multiple_choice',
            'skill_category': 'reading',
            'target_level': 'intermediate',
            'options': ['A Story of Failure', 'Overcoming Challenges', 'A Simple Life', 'Modern Problems'],
            'correct_answer': 'Overcoming Challenges',
            'explanation': 'The text describes overcoming obstacles and challenges.',
            'difficulty': 3,
            'points': 2,
        },

        # True/False Questions
        {
            'question_text': 'True or False: The capital of Australia is Sydney.',
            'question_type': 'true_false',
            'skill_category': 'mixed',
            'target_level': 'beginner',
            'correct_answer': 'False',
            'explanation': 'The capital of Australia is Canberra, not Sydney.',
            'difficulty': 1,
            'points': 1,
        },
        {
            'question_text': 'True or False: Photosynthesis occurs in animal cells.',
            'question_type': 'true_false',
            'skill_category': 'mixed',
            'target_level': 'intermediate',
            'correct_answer': 'False',
            'explanation': 'Photosynthesis occurs in plant cells, not animal cells.',
            'difficulty': 3,
            'points': 2,
        },

        # More Grammar Questions
        {
            'question_text': 'Which sentence is grammatically correct?',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'intermediate',
            'options': [
                'She don\'t like coffee.',
                'She doesn\'t likes coffee.',
                'She doesn\'t like coffee.',
                'She doesn\'t liking coffee.'
            ],
            'correct_answer': 'She doesn\'t like coffee.',
            'explanation': 'Third person singular requires "doesn\'t" + base verb form.',
            'difficulty': 3,
            'points': 2,
        },
        {
            'question_text': 'Choose the correct passive voice: "The letter _____ by the secretary yesterday."',
            'question_type': 'multiple_choice',
            'skill_category': 'grammar',
            'target_level': 'advanced',
            'options': ['was sent', 'is sent', 'will be sent', 'has been sent'],
            'correct_answer': 'was sent',
            'explanation': 'Past simple passive is formed with "was/were" + past participle.',
            'difficulty': 4,
            'points': 3,
        },

        # Vocabulary Questions
        {
            'question_text': 'What is a synonym for "happy"?',
            'question_type': 'multiple_choice',
            'skill_category': 'vocabulary',
            'target_level': 'beginner',
            'options': ['Sad', 'Joyful', 'Angry', 'Tired'],
            'correct_answer': 'Joyful',
            'explanation': '"Joyful" means the same as "happy".',
            'difficulty': 1,
            'points': 1,
        },
        {
            'question_text': 'Choose the word that best fits: "The _____ of the crime was never found."',
            'question_type': 'multiple_choice',
            'skill_category': 'vocabulary',
            'target_level': 'advanced',
            'options': ['perpetrator', 'victim', 'witness', 'judge'],
            'correct_answer': 'perpetrator',
            'explanation': '"Perpetrator" is the person who commits a crime.',
            'difficulty': 4,
            'points': 3,
        },

        # Mixed Skills Questions
        {
            'question_text': 'What would you say in this situation: Someone asks for directions to the nearest bank.',
            'question_type': 'multiple_choice',
            'skill_category': 'mixed',
            'target_level': 'intermediate',
            'options': [
                'The bank is closed today.',
                'Go straight and turn left at the corner.',
                'I don\'t have any money.',
                'Banks are dangerous places.'
            ],
            'correct_answer': 'Go straight and turn left at the corner.',
            'explanation': 'This is the appropriate response when giving directions.',
            'difficulty': 3,
            'points': 2,
        },
        {
            'question_text': 'Complete the sentence with the correct word: "She was _____ when she heard the news."',
            'question_type': 'multiple_choice',
            'skill_category': 'mixed',
            'target_level': 'intermediate',
            'options': ['delight', 'delighted', 'delightful', 'delighting'],
            'correct_answer': 'delighted',
            'explanation': 'We use the adjective "delighted" to describe an emotional state.',
            'difficulty': 3,
            'points': 2,
        }
    ]

    # Create questions in the database
    created_count = 0
    for i, q_data in enumerate(sample_questions, 1):
        try:
            question, created = AssessmentQuestion.objects.get_or_create(
                question_text=q_data['question_text'],
                defaults={
                    'question_type': q_data['question_type'],
                    'skill_category': q_data['skill_category'],
                    'target_level': q_data['target_level'],
                    'options': q_data.get('options'),
                    'correct_answer': q_data['correct_answer'],
                    'explanation': q_data['explanation'],
                    'difficulty': q_data['difficulty'],
                    'points': q_data['points'],
                    'estimated_time_seconds': 60,
                    'is_active': True,
                }
            )

            if created:
                created_count += 1
                print(f"✅ Created question {i}: {q_data['question_text'][:50]}...")
            else:
                print(f"⚠️ Question {i} already exists: {q_data['question_text'][:50]}...")

        except Exception as e:
            print(f"❌ Error creating question {i}: {e}")

    print(f"\n🎉 Sample assessment creation completed!")
    print(f"📊 Total questions processed: {len(sample_questions)}")
    print(f"✅ New questions created: {created_count}")
    print(f"⚠️ Existing questions skipped: {len(sample_questions) - created_count}")

    return created_count

def show_statistics():
    """Show statistics about the assessment questions"""
    print("\n📊 Assessment Questions Statistics:")
    print("=" * 50)

    total_questions = AssessmentQuestion.objects.count()
    print(f"Total questions: {total_questions}")

    # Questions by type
    print("\n📋 Questions by Type:")
    for q_type in AssessmentQuestion.QUESTION_TYPES:
        count = AssessmentQuestion.objects.filter(question_type=q_type[0]).count()
        print(f"  {q_type[1]}: {count}")

    # Questions by skill category
    print("\n🎯 Questions by Skill Category:")
    for category in AssessmentQuestion.SKILL_CATEGORIES:
        count = AssessmentQuestion.objects.filter(skill_category=category[0]).count()
        print(f"  {category[1]}: {count}")

    # Questions by difficulty
    print("\n📈 Questions by Difficulty:")
    for diff in range(1, 6):
        count = AssessmentQuestion.objects.filter(difficulty=diff).count()
        print(f"  Level {diff}: {count} questions")

    # Questions by target level
    print("\n🎓 Questions by Target Level:")
    for level in AssessmentQuestion.LEVEL_TARGET:
        count = AssessmentQuestion.objects.filter(target_level=level[0]).count()
        print(f"  {level[1]}: {count}")

def main():
    """Main function to create sample data"""
    print("🚀 Creating Sample Assessment Questions")
    print("=" * 50)

    try:
        created_count = create_sample_assessment_questions()
        show_statistics()

        print("\n✅ Sample assessment questions created successfully!")
        print("🌐 You can now test the assessment system at: /assessments/determine-level/")
        print("⚙️ Manage questions in Django admin at: /admin/assessment/assessmentquestion/")

    except Exception as e:
        print(f"❌ Error creating sample questions: {e}")
        return False

    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
