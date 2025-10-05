import re

def parseCorrections(text):
    console = []
    console.append(f'Parsing corrections from text: {text[:200]}...')

    correctionsMatch = re.search(r'\[CORRECTIONS\](.*?)\[/CORRECTIONS\]', text, re.DOTALL | re.IGNORECASE)
    if not correctionsMatch:
        console.append('No corrections block found')
        return {'mainText': text, 'corrections': []}

    correctionsText = correctionsMatch.group(1).strip()
    mainText = text.replace(correctionsMatch.group(0), '').strip()

    console.append(f'Corrections text to parse: {correctionsText[:200]}...')
    corrections = []

    # Split by section headers - simplified version
    grammarSection = None
    pronunciationSection = None

    # Find grammar section
    grammarMatch = re.search(r'(?:خطاهای گرامری|گرامری|grammar)\s*:?(.*?)(?=(?:مشکلات تلفظی|tلفظی|pronunciation|problems|$))', correctionsText, re.DOTALL | re.IGNORECASE)
    if grammarMatch:
        grammarSection = grammarMatch.group(1).strip()

    # Find pronunciation section
    pronunciationMatch = re.search(r'(?:مشکلات تلفظی|tلفظی|pronunciation|problems)\s*:?(.*?)$', correctionsText, re.DOTALL | re.IGNORECASE)
    if pronunciationMatch:
        pronunciationSection = pronunciationMatch.group(1).strip()

    console.append(f'Parsed sections: grammar={bool(grammarSection)}, pronunciation={bool(pronunciationSection)}')

    # Parse grammar corrections
    if grammarSection:
        grammarContent = re.sub(r'^(?:خطاهای گرامری|گرامری|grammar):?\s*', '', grammarSection, flags=re.IGNORECASE)
        grammarItems = re.split(r'[•-]', grammarContent)
        grammarItems = [item.strip() for item in grammarItems if item.strip() and len(item.strip()) > 10]

        console.append(f'Grammar items found: {len(grammarItems)}')
        for i, item in enumerate(grammarItems[:3]):  # Show first 3
            console.append(f'  {i+1}. {item[:100]}...')

        # Actually parse the grammar corrections
        for item in grammarItems:
            console.append(f'Processing grammar item: {item[:150]}...')

            # Look for original sentence
            original_match = re.search(r'(?:جمله اصلی|original|اصل)\s*:?\s*[""\'"]?([^""\'"\n]+)[""\'"]?', item, re.IGNORECASE)
            if original_match:
                original = original_match.group(1).strip()

                # Look for corrected sentence
                corrected_match = re.search(r'(?:اصلاح شده|corrected|اصلاح)\s*:?\s*[""\'"]?([^""\'"\n]+)[""\'"]?', item, re.IGNORECASE)
                corrected = corrected_match.group(1).strip() if corrected_match else ''

                # Look for explanation
                explanation_match = re.search(r'(?:توضیح|explanation)\s*:?\s*[""\'"]?([^""\'"\n]+)[""\'"]?', item, re.IGNORECASE)
                explanation = explanation_match.group(1).strip() if explanation_match else ''

                corrections.append({
                    'type': 'grammar',
                    'original': original,
                    'corrected': corrected,
                    'explanation': explanation
                })
                console.append(f'Successfully parsed grammar correction: {original[:50]}... -> {corrected[:50]}...')

    # Parse pronunciation corrections
    if pronunciationSection:
        pronunciationContent = re.sub(r'^(?:مشکلات تلفظی|tلفظی|pronunciation|problems):?\s*', '', pronunciationSection, flags=re.IGNORECASE)
        pronunciationItems = re.split(r'[•-]', pronunciationContent)
        pronunciationItems = [item.strip() for item in pronunciationItems if item.strip() and len(item.strip()) > 5]

        console.append(f'Pronunciation items found: {len(pronunciationItems)}')
        for i, item in enumerate(pronunciationItems[:3]):  # Show first 3
            console.append(f'  {i+1}. {item[:100]}...')

        # Simple parsing for now
        for item in pronunciationItems:
            if '"word"' in item.lower() or 'کلمه' in item.lower():
                corrections.append({
                    'type': 'pronunciation',
                    'word': 'Sample word',
                    'phonetic': 'Sample phonetic',
                    'tip': 'Sample tip'
                })

    console.append(f'Final parsed corrections: {len(corrections)} items')

    return {
        'mainText': mainText,
        'corrections': corrections,
        'debug': console
    }

# Test with sample response
sample_response = """Oh, you went to school yesterday? That's interesting! What did you do there?

[CORRECTIONS]
خطاهای گرامری:
• جمله اصلی: "I goed to school yesterday because I has many homework"
• اصلاح شده: "I went to school yesterday because I had a lot of homework"
• توضیح: "از 'goed' به 'went' تغییر دهید و از 'has' به 'had' تغییر دهید"

مشکلات تلفظی:
• کلمه مشکل‌دار: "yesterday"
• تلفظ صحیح: "ˈjɛstə(r)deɪ"
• نکته: "حرف 'y' در ابتدای کلمه مثل 'ی' فارسی تلفظ می‌شود"
[/CORRECTIONS]"""

result = parseCorrections(sample_response)

print("=== DEBUG OUTPUT ===")
for line in result['debug']:
    print(line)

print("\n=== RESULT ===")
print(f"Main text: {result['mainText'][:200]}...")
print(f"Corrections count: {len(result['corrections'])}")
if result['corrections']:
    print(f"First correction: {result['corrections'][0]}")
