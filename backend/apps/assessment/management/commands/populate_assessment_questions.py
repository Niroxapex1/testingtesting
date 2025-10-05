from django.core.management.base import BaseCommand
from apps.assessment.models import AssessmentQuestion

class Command(BaseCommand):
    help = 'Populate the database with sample assessment questions'

    def handle(self, *args, **options):
        # Sample questions for level determination
        questions_data = [
            {
                'question_text': 'What is your name?',
                'question_type': 'open_ended',
                'correct_answer': 'any name',
                'explanation': 'Any name is acceptable for this question.',
                'difficulty': 1,
                'skill_category': 'mixed',
                'age_group': 'all'
            },
            {
                'question_text': 'Where are you from?',
                'question_type': 'open_ended',
                'correct_answer': 'any place',
                'explanation': 'Any place name is acceptable.',
                'difficulty': 1,
                'skill_category': 'mixed',
                'age_group': 'all'
            },
            {
                'question_text': 'I _____ a student. (am/is/are)',
                'question_type': 'multiple_choice',
                'options': ['am', 'is', 'are'],
                'correct_answer': 'am',
                'explanation': 'The correct form is "am" for first person singular with "I".',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'teen'
            },
            {
                'question_text': 'She _____ to school every day. (go/goes/going)',
                'question_type': 'multiple_choice',
                'options': ['go', 'goes', 'going'],
                'correct_answer': 'goes',
                'explanation': 'We add "es" to verbs ending in "o" for third person singular.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'child'
            },
            {
                'question_text': 'If I _____ rich, I would travel the world. (was/were/be/am)',
                'question_type': 'multiple_choice',
                'options': ['was', 'were', 'be', 'am'],
                'correct_answer': 'were',
                'explanation': 'We use "were" for hypothetical situations in the past subjunctive.',
                'difficulty': 3,
                'skill_category': 'grammar',
                'age_group': 'adult'
            },
            {
                'question_text': 'Complete the sentence: "The book _____ on the table." (is/are/were)',
                'question_type': 'multiple_choice',
                'options': ['is', 'are', 'were'],
                'correct_answer': 'is',
                'explanation': 'We use "is" for singular subjects in present tense.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'Choose the correct word: "They _____ happy to see you." (was/were/be)',
                'question_type': 'multiple_choice',
                'options': ['was', 'were', 'be'],
                'correct_answer': 'were',
                'explanation': 'We use "were" for plural subjects in past tense.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'What is the opposite of "hot"?',
                'question_type': 'open_ended',
                'correct_answer': 'cold',
                'explanation': 'Cold is the opposite of hot.',
                'difficulty': 1,
                'skill_category': 'vocabulary',
                'age_group': 'child'
            },
            {
                'question_text': 'Choose the correct preposition: "I am interested _____ learning English." (in/on/at)',
                'question_type': 'multiple_choice',
                'options': ['in', 'on', 'at'],
                'correct_answer': 'in',
                'explanation': 'We use "interested in" to express interest in something.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'adult'
            },
            {
                'question_text': 'Complete: "She _____ her homework yesterday." (finish/finishes/finished)',
                'question_type': 'multiple_choice',
                'options': ['finish', 'finishes', 'finished'],
                'correct_answer': 'finished',
                'explanation': 'We use the past simple tense for completed actions in the past.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'teen'
            },
            {
                'question_text': 'What time is it? (Simple clock reading question)',
                'question_type': 'open_ended',
                'correct_answer': 'any time expression',
                'explanation': 'Any reasonable time expression is acceptable.',
                'difficulty': 1,
                'skill_category': 'mixed',
                'age_group': 'all'
            },
            {
                'question_text': 'Choose the correct article: "I saw _____ elephant at the zoo." (a/an/the)',
                'question_type': 'multiple_choice',
                'options': ['a', 'an', 'the'],
                'correct_answer': 'an',
                'explanation': 'We use "an" before words that start with vowel sounds.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'Complete the question: "_____ are you?" (What/How/Where)',
                'question_type': 'multiple_choice',
                'options': ['What', 'How', 'Where'],
                'correct_answer': 'How',
                'explanation': 'We use "How are you?" to ask about someone\'s condition.',
                'difficulty': 1,
                'skill_category': 'mixed',
                'age_group': 'all'
            },
            {
                'question_text': 'Choose the correct form: "He _____ to the store yesterday." (go/went/goes)',
                'question_type': 'multiple_choice',
                'options': ['go', 'went', 'goes'],
                'correct_answer': 'went',
                'explanation': 'We use "went" as the past simple form of "go".',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'What is the plural of "child"?',
                'question_type': 'open_ended',
                'correct_answer': 'children',
                'explanation': 'Children is the irregular plural form of child.',
                'difficulty': 2,
                'skill_category': 'vocabulary',
                'age_group': 'child'
            },
            {
                'question_text': 'Complete: "I _____ born in 1990." (was/were/am)',
                'question_type': 'multiple_choice',
                'options': ['was', 'were', 'am'],
                'correct_answer': 'was',
                'explanation': 'We use "was" for first person singular in past simple tense.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'adult'
            },
            {
                'question_text': 'Choose the correct word: "Please _____ the door." (close/closed/closing)',
                'question_type': 'multiple_choice',
                'options': ['close', 'closed', 'closing'],
                'correct_answer': 'close',
                'explanation': 'We use the base form of the verb after "please" in polite requests.',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'What day comes after Monday?',
                'question_type': 'open_ended',
                'correct_answer': 'tuesday',
                'explanation': 'Tuesday comes after Monday.',
                'difficulty': 1,
                'skill_category': 'vocabulary',
                'age_group': 'child'
            },
            {
                'question_text': 'Complete the sentence: "We _____ pizza for dinner last night." (eat/ate/eaten)',
                'question_type': 'multiple_choice',
                'options': ['eat', 'ate', 'eaten'],
                'correct_answer': 'ate',
                'explanation': 'We use "ate" as the past simple form of "eat".',
                'difficulty': 2,
                'skill_category': 'grammar',
                'age_group': 'all'
            },
            {
                'question_text': 'Choose the correct possessive: "This is _____ book." (my/me/I)',
                'question_type': 'multiple_choice',
                'options': ['my', 'me', 'I'],
                'correct_answer': 'my',
                'explanation': 'We use "my" to show possession before a noun.',
                'difficulty': 1,
                'skill_category': 'grammar',
                'age_group': 'teen'
            }
        ]

        created_count = 0
        for q_data in questions_data:
            question, created = AssessmentQuestion.objects.get_or_create(
                question_text=q_data['question_text'],
                defaults=q_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created question: {question.question_text[:50]}...')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} assessment questions')
        )

        total_questions = AssessmentQuestion.objects.count()
        self.stdout.write(
            self.style.SUCCESS(f'Total questions in database: {total_questions}')
        )
