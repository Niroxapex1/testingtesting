# AI Teacher Platform - Development Guidelines

## Project Overview
This is a Django-based e-learning platform focused on language teaching with AI integration. The platform combines traditional course management with AI-powered features like text-to-speech and intelligent content analysis.

## Core Architecture

### Django Apps Structure
- `account`: User management and authentication
- `ai`: AI integration services
- `assessment`: Student assessment and tracking
- `conversations`: TTS and conversation features
- `course`: Core course content management
- `home`: Landing page and general site content

### Key Models
- `course.models.CoursesModel`: Main course container
- `course.models.LessonsModel`: Individual lessons within courses
- `course.models.PartsModel`: Different types of lesson components (vocabulary, grammar, etc.)
- Example: 
```python
class PartsModel(models.Model):
    TYPE_CHOICES = (
        ('Vocabulary','vocabulary'),
        ('Grammar','grammar'),
        # ... other types
    )
```

## AI Integration

### OpenAI Integration
- Configuration in `config/aiapi.py`
- Requires environment variables:
  - `OPENAI_APIKEY`
  - `OPENAI_API_BASE_URL`

### Text-to-Speech (Silero)
- Implementation in `apps/conversations/tts.py`
- Uses Silero TTS model for voice generation
- Manages model loading and caching
- Supports specific voice IDs (24, 31, 35, 38)

## Frontend Structure

### Template Hierarchy
- Base template: `templates/_base.html`
- Includes RTL support and dark mode
- Uses Bootstrap 5.x with custom RTL styling

### Static Assets
- CSS: `static/css/style-rtl.css`
- Custom styles: `static/css/custom.css`
- JS: `static/js/functions.js`

## Development Workflow

### Environment Setup
1. Create virtual environment
2. Install dependencies
3. Configure environment variables for OpenAI
4. Run migrations: `python manage.py migrate`

### TTS Development
- First run requires internet for model download
- Use `preload_silero` management command for initial setup
- Test with allowed voice IDs (24, 31, 35, 38)

### Adding Course Content
1. Create `CoursesModel` instance
2. Add lessons through `LessonsModel`
3. Create appropriate `PartsModel` instances with content
4. Content is stored as JSON for flexibility

## Common Patterns

### Content Types
Use `PartsModel.TYPE_CHOICES` for different content types:
- Vocabulary
- Grammar
- Writing
- Listening
- etc.

### Media Handling
- Course posters: `media/courses/posters/`
- Question images: `media/questions/images/`
- Voice files: `media/questions/voices/`