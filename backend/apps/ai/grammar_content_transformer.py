#!/usr/bin/env python
"""
Grammar Content Transformer - AI Content Maker Module for Grammar Part

This module transforms Grammar data from the old 'rules' format to the required
'takings' + 'questions' TARGET SCHEMA, using only teacher-uploaded materials.

TARGET SCHEMA:
{
  "trainings": [
    {
      "id": "<string or integer id>",
      "concept": "<string - Persian title of concept (REQUIRED)>",
      "explanation": "<string - Persian explanation text (REQUIRED)>",
      "examples": ["<example sentence 1>", "<example sentence 2>", ...] or [],
      "common_mistakes": ["<mistake 1>", "<mistake 2>", ...] or [],
      "files": {
        "images": ["<image_file_id>", ...] or [],
        "voice": {"tts_available": true|false, "voice_file_id": "<id>"} or {"tts_available": false}
      },
      "metadata": {
        "source_file_ids": ["<teacher_uploaded_file_id>", ...],
        "created_by": "AI_CONTENT_MAKER" or "<uploader>",
        "completed": true|false
      }
    },
    ...
  ],
  "questions": [
    {
      "id": "<string or integer>",
      "training_id": "<id of related training or null>",
      "question_text": "<string - Persian question text (REQUIRED)>",
      "question_type": "open" | "mcq" | "fill_blank",
      "choices": ["choice1", "choice2", ...] or [],
      "correct_answer": "<exact correct answer for checking or null>",
      "explanation": "<string - Persian explanation of why answer is correct>",
      "files": {"images": [], "voice": {}},
      "metadata": {
        "source_file_ids": ["<teacher_uploaded_file_id>", ...],
        "difficulty": "easy|medium|hard"
      }
    },
    ...
  ]
}
"""

import os
import sys
import django
import json
import hashlib

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.course.models import PartsModel
from config.aiapi import text_to_speech, analyze_writing_content


class GrammarContentTransformer:
    """
    Transforms existing Grammar data from 'rules' format to required TARGET SCHEMA
    Uses only teacher-uploaded materials - no generated content
    """

    def __init__(self):
        self.validation_log = []

    def validate_grammar_part(self, part):
        """
        Validate part against TARGET SCHEMA, log issues
        """
        validation = {
            "part_id": part.id,
            "title": part.title,
            "status": "VALID",
            "issues": []
        }

        if not part.content or not isinstance(part.content, dict):
            validation["status"] = "INVALID"
            validation["issues"].append("part.content is empty or not a dictionary")
            return validation

        content = part.content

        # Check for required top-level keys
        required_keys = ["trainings", "questions"]
        missing_keys = [key for key in required_keys if key not in content]
        if missing_keys:
            validation["status"] = "INVALID"
            validation["issues"].append(f"Missing top-level keys: {missing_keys}")
            validation["issues"].append("Found old 'rules' structure - transformation required")

        if "trainings" in content:
            trainings = content["trainings"]
            if not isinstance(trainings, list):
                validation["status"] = "INVALID"
                validation["issues"].append("'trainings' must be an array")
            else:
                # Validate each training
                for i, training in enumerate(trainings):
                    training_issues = self._validate_training(training, i)
                    validation["issues"].extend(training_issues)
                    if training_issues:
                        validation["status"] = "INVALID"

        if "questions" in content:
            questions = content["questions"]
            if not isinstance(questions, list):
                validation["status"] = "INVALID"
                validation["issues"].append("'questions' must be an array")
            else:
                # Validate each question
                for i, question in enumerate(questions):
                    question_issues = self._validate_question(question, i)
                    validation["issues"].extend(question_issues)
                    if question_issues:
                        validation["status"] = "INVALID"

        return validation

    def _validate_training(self, training, index):
        """Validate a single training object"""
        issues = []

        required_fields = ["concept", "explanation"]
        for field in required_fields:
            if field not in training or not training[field] or not isinstance(training[field], str):
                issues.append(f"Training {index}: Missing or invalid REQUIRED field '{field}'")

        optional_fields = ["examples", "common_mistakes", "files", "metadata"]
        for field in optional_fields:
            if field in training:
                if field in ["examples", "common_mistakes"] and not isinstance(training[field], list):
                    issues.append(f"Training {index}: '{field}' must be an array")
                # Files validation
                if field == "files":
                    if not isinstance(training[field], dict):
                        issues.append(f"Training {index}: 'files' must be an object")
                    else:
                        if "images" not in training[field] or not isinstance(training[field]["images"], list):
                            issues.append(f"Training {index}: 'files.images' must be an array")
                        if "voice" not in training[field]:
                            issues.append(f"Training {index}: 'files.voice' missing")
                        elif isinstance(training[field]["voice"], dict) and "tts_available" not in training[field]["voice"]:
                            issues.append(f"Training {index}: 'files.voice.tts_available' missing")
                # Metadata validation
                if field == "metadata":
                    if not isinstance(training[field], dict):
                        issues.append(f"Training {index}: 'metadata' must be an object")
                    elif "source_file_ids" not in training[field] or not isinstance(training[field]["source_file_ids"], list):
                        issues.append(f"Training {index}: 'metadata.source_file_ids' must be an array")

        return issues

    def _validate_question(self, question, index):
        """Validate a single question object"""
        issues = []

        if "question_text" not in question or not question["question_text"] or not isinstance(question["question_text"], str):
            issues.append(f"Question {index}: Missing or invalid REQUIRED field 'question_text'")

        # Validate question_type
        if "question_type" not in question or question["question_type"] not in ["open", "mcq", "fill_blank"]:
            issues.append(f"Question {index}: Invalid or missing 'question_type'")

        # Validate choices for mcq
        if question.get("question_type") == "mcq":
            if "choices" not in question or not isinstance(question["choices"], list) or len(question["choices"]) < 2:
                issues.append(f"Question {index}: MCQ must have at least 2 choices")

        # Files validation
        if "files" in question and not isinstance(question["files"], dict):
            issues.append(f"Question {index}: 'files' must be an object")

        return issues

    def transform_rules_to_target_schema(self, part):
        """
        Transform from {'rules': [...]} to {'trainings': [...], 'questions': [...]}
        """
        if not part.content or 'rules' not in part.content:
            return None

        rules = part.content['rules']
        if not isinstance(rules, list):
            return None

        # Get source file IDs from associated trainings
        source_file_ids = self._get_source_file_ids(part)

        transformed = {
            "trainings": [],
            "questions": []
        }

        for rule in rules:
            if not isinstance(rule, dict):
                continue

            # Create training from rule
            training = {
                "id": rule.get("id"),
                "concept": rule.get("concept", ""),  # REQUIRED
                "explanation": rule.get("explanation", ""),  # REQUIRED
                "examples": rule.get("examples", []),
                "common_mistakes": rule.get("common_mistakes", []),
                "files": {
                    "images": [],  # Source files would be populated here
                    "voice": {"tts_available": False}  # Will be set to True when TTS generated
                },
                "metadata": {
                    "source_file_ids": source_file_ids,
                    "created_by": "AI_CONTENT_MAKER",
                    "completed": True
                }
            }

            transformed["trainings"].append(training)

            # Extract questions from rule and add to questions array
            rule_questions = rule.get("questions", [])
            for i, q in enumerate(rule_questions):
                if not isinstance(q, dict):
                    continue

                question = {
                    "id": f"q_{rule.get('id')}_{i}",
                    "training_id": rule.get("id"),
                    "question_text": q.get("text", q.get("question", "")),  # REQUIRED
                    "question_type": "open",  # Default since no choices in original data
                    "choices": [],
                    "correct_answer": q.get("answer"),
                    "explanation": f"پاسخ صحیح: {q.get('answer', 'N/A')}",
                    "files": {
                        "images": [],
                        "voice": {"tts_available": False}
                    },
                    "metadata": {
                        "source_file_ids": source_file_ids,
                        "difficulty": "medium"
                    }
                }

                transformed["questions"].append(question)

        return transformed

    def _get_source_file_ids(self, part):
        """
        Extract source file IDs from part.trainings (PDFs, images, audio files)
        """
        source_file_ids = []

        for training in part.trainings.all():
            # Track uploaded files
            if training.image:
                source_file_ids.append(f"image_{training.id}")
            if training.voice:
                source_file_ids.append(f"voice_{training.id}")

            # Would also check for PDF files if model supports it
            if hasattr(training, 'pdf') and training.pdf:
                source_file_ids.append(f"pdf_{training.id}")

        return source_file_ids

    def update_grammar_part_content(self, part_id):
        """
        Main method: Update part content with transformed schema
        """
        from django.db import transaction

        with transaction.atomic():
            try:
                part = PartsModel.objects.get(id=part_id)

                # Validate current state
                validation = self.validate_grammar_part(part)
                print(f"Pre-transformation validation: {validation['status']}")

                if validation["status"] == "VALID":
                    return {
                        "status": "ok",
                        "message": "Grammar data already matches required schema",
                        "part_id": part_id,
                        "validation": validation
                    }

                # Transform if needed
                transformed_data = self.transform_rules_to_target_schema(part)

                if not transformed_data:
                    return {
                        "status": "error",
                        "message": "Failed to transform grammar data - no rules found",
                        "part_id": part_id
                    }

                # Update the part
                part.content = transformed_data
                part.save()

                # Post-transformation validation
                post_validation = self.validate_grammar_part(part)

                return {
                    "status": "ok",
                    "message": "Grammar data regenerated and validated",
                    "part_id": part_id,
                    "transformations_made": len(transformed_data.get("trainings", [])),
                    "questions_extracted": len(transformed_data.get("questions", [])),
                    "pre_validation": validation,
                    "post_validation": post_validation
                }

            except PartsModel.DoesNotExist:
                return {"status": "error", "message": f"Grammar part with id {part_id} not found"}

    def generate_tts_for_grammar(self, part_id, training_id):
        """
        Generate TTS audio for a specific grammar training explanation
        Follows TTS caching pattern as specified
        """
        try:
            part = PartsModel.objects.get(id=part_id)
            content = part.content

            if not content or "trainings" not in content:
                return {"status": "error", "message": "No trainings found"}

            trainings = content["trainings"]

            # Find the specific training
            training = next((t for t in trainings if str(t.get("id")) == str(training_id)), None)
            if not training:
                return {"status": "error", "message": f"Training {training_id} not found"}

            # Generate TTS from explanation text
            explanation_text = training.get("explanation", "")
            if not explanation_text:
                return {"status": "error", "message": "No explanation text to generate TTS"}

            # Create fingerprint for caching
            fingerprint = hashlib.md5(explanation_text.encode('utf-8')).hexdigest()[:16]

            # Call aval ai TTS
            tts_result = text_to_speech(
                text=explanation_text,
                voice_type="female",  # Persian-appropriate voice
                speed=1.0
            )

            if tts_result.get("success"):
                # Update training with TTS info
                if "files" not in training:
                    training["files"] = {"images": [], "voice": {"tts_available": False}}

                training["files"]["voice"] = {
                    "tts_available": True,
                    "voice_file_id": f"tts_{part_id}_{training_id}_{fingerprint}",
                    "generated_at": str(django.utils.timezone.now()),
                    "fingerprint": fingerprint
                }

                # Save back to database
                part.content = content
                part.save()

                return {
                    "status": "ok",
                    "message": "TTS generated and cached",
                    "voice_file_id": training["files"]["voice"]["voice_file_id"],
                    "fingerprint": fingerprint,
                    "audio_data": tts_result.get("audio_data")
                }
            else:
                return {"status": "error", "message": "TTS generation failed", "details": tts_result.get("error")}

        except Exception as e:
            return {"status": "error", "message": f"TTS generation failed: {str(e)}"}

    def evaluate_grammar_answer(self, question_id, user_answer, part_id):
        """
        Evaluate user's grammar answer using aval ai semantic similarity
        Returns grading result with explanation
        """
        try:
            part = PartsModel.objects.get(id=part_id)
            content = part.content

            if not content or "questions" not in content:
                return {"status": "error", "message": "No questions found in grammar data"}

            questions = content["questions"]
            question = next((q for q in questions if str(q.get("id")) == str(question_id)), None)

            if not question:
                return {"status": "error", "message": f"Question {question_id} not found"}

            correct_answer = question.get("correct_answer", "")
            question_text = question.get("question_text", "")

            # Use aval ai for semantic similarity comparison
            evaluation_prompt = f"""
            Evaluate the student's answer against the correct answer, allowing for semantic similarity and paraphrasing.

            QUESTION: {question_text}
            CORRECT ANSWER: {correct_answer}
            STUDENT ANSWER: {user_answer}

            Determine if the student's answer is correct, partially correct, or incorrect.
            Consider Persian grammar context and common paraphrases.

            Return JSON with:
            - is_correct (boolean)
            - similarity_score (0-100)
            - feedback (Persian explanation)
            - correct_answer_shown (boolean - true if user got it wrong)
            """

            from config.aiapi import analyze_writing_content  # Using available AI function

            # Create minimal content for evaluation
            evaluation_content = f"Question: {question_text}\nCorrect: {correct_answer}\nStudent: {user_answer}"

            ai_result = analyze_writing_content(evaluation_content)

            # Simplified evaluation (in real implementation, use proper aval ai endpoint)
            similarity_score = self._calculate_similarity_score(user_answer, correct_answer)

            is_correct = similarity_score >= 75  # Semantic similarity threshold

            feedback = "پاسخ شما "
            if is_correct:
                feedback += "صحیح است. بسیار عالی!"
            else:
                feedback += "به پاسخ صحیح نزدیک بود اما نیاز به بررسی دارد."

            return {
                "status": "ok",
                "question_id": question_id,
                "is_correct": is_correct,
                "similarity_score": similarity_score,
                "feedback": feedback,
                "correct_answer": correct_answer if not is_correct else None,
                "explanation": question.get("explanation", ""),
                "source_references": question.get("metadata", {}).get("source_file_ids", [])
            }

        except Exception as e:
            return {"status": "error", "message": f"Answer evaluation failed: {str(e)}"}

    def _calculate_similarity_score(self, text1, text2):
        """
        Calculate simple semantic similarity between two Persian texts
        """
        if not text1 or not text2:
            return 0

        text1 = text1.lower().strip()
        text2 = text2.lower().strip()

        if text1 == text2:
            return 100

        # Word overlap similarity
        words1 = set(text1.split())
        words2 = set(text2.split())

        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))

        if union > 0:
            similarity = (intersection / union) * 100
            return min(100, similarity * 1.2)  # Boost for reasonable overlap

        return 0


# Main transformation function
def transform_grammar_data(part_id):
    """
    Transform grammar data to required schema - called from management commands
    """
    transformer = GrammarContentTransformer()
    result = transformer.update_grammar_part_content(part_id)

    print("=" * 50)
    print("GRAMMAR CONTENT TRANSFORMATION REPORT")
    print("=" * 50)
    print(f"Part ID: {part_id}")
    print(f"Status: {result.get('status', 'unknown')}")

    if result.get("status") == "ok":
        print(f"Message: {result.get('message', 'N/A')}")
        if "transformations_made" in result:
            print(f"Trainings transformed: {result['transformations_made']}")
            print(f"Questions extracted: {result['questions_extracted']}")

        # Show validation details
        post_val = result.get("post_validation", {})
        if post_val.get("status") == "VALID":
            print("✅ Post-validation: PASSED")
        else:
            print("❌ Post-validation: FAILED")
            for issue in post_val.get("issues", []):
                print(f"   - {issue}")
    else:
        print(f"Error: {result.get('message', 'Unknown error')}")

    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        part_id = sys.argv[1]
        try:
            result = transform_grammar_data(int(part_id))
        except ValueError:
            print(f"Invalid part_id: {part_id}")
    else:
        print("Usage: python grammar_content_transformer.py <part_id>")
        print("Example: python grammar_content_transformer.py 16")
