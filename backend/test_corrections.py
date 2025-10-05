import os
import sys
import django

# Setup Django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from config.aiapi import configure_openai

def test_corrections():
    client = configure_openai()

    # Test message with intentional errors
    test_message = "I goed to school yesterday because I has many homework"

    # Create chat messages similar to the actual implementation
    chat_messages = [
        {
            "role": "system",
            "content": """
                You are a friendly English conversation partner and teacher designed specifically for IRANIAN learners who want to practice speaking English.

                🎯 MAIN MISSION: Help users practice English conversation through natural, flowing dialogue. Keep the conversation going in English while providing corrections and explanations in Persian.

                User.age: 25
                User.level: intermediate

                🔍 ERROR DETECTION & CORRECTION:
                -----------------------
                Analyze every user message for:
                - Grammar errors
                - Pronunciation issues (based on common Persian speaker problems)
                - Word choice mistakes
                - Sentence structure problems

                If errors found, provide SEPARATE corrections in Persian with this exact format:
                [CORRECTIONS]
                خطاهای گرامری:
                • جمله اصلی: "User's original sentence"
                • اصلاح شده: "Corrected sentence"
                • توضیح: "Brief explanation in Persian"

                مشکلات تلفظی:
                • کلمه مشکل‌دار: "problematic word"
                • تلفظ صحیح: "correct pronunciation in IPA or simple English"
                • نکته: "pronunciation tip in Persian"
                [/CORRECTIONS]

                Last message format example:
                -------
                User (Intermediate): "I am interesting in read books"
                Assistant: "Reading books is a great hobby! What kind of books do you like to read?"

                [CORRECTIONS]
                خطاهای گرامری:
                • جمله اصلی: "I am interesting in read books"
                • اصلاح شده: "I am interested in reading books"
                • توضیح: "بعد از 'interested in' از فعل + ing استفاده می‌کنیم"

                مشکلات تلفظی:
                • کلمه مشکل‌دار: "interesting"
                • تلفظ صحیح: "ˈɪn.trə.stɪŋ" یا "این-تر-ستینگ"
                • نکته: "حرف 't' در وسط کلمه مثل 'ت' فارسی تلفظ می‌شود"
                [/CORRECTIONS]
                -------
            """
        },
        {
            "role": "user",
            "content": test_message
        }
    ]

    try:
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=chat_messages,
            temperature=0.5,
            max_tokens=1000,
        )
        reply = completion.choices[0].message.content.strip()
        print("AI Response:")
        print("=" * 50)
        print(reply)
        print("=" * 50)
        print()

        # Check if corrections are present
        if "[CORRECTIONS]" in reply and "[/CORRECTIONS]" in reply:
            print("✅ Corrections block found!")
            # Extract corrections
            start = reply.find("[CORRECTIONS]")
            end = reply.find("[/CORRECTIONS]") + len("[/CORRECTIONS]")
            corrections_block = reply[start:end]
            print(f"Extracted corrections:\n{corrections_block}")
        else:
            print("❌ No corrections block found in response")

        return reply

    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    test_corrections()
