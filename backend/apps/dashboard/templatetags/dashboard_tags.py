from django import template
from django.urls import reverse
from django.utils.safestring import mark_safe
import json

register = template.Library()


@register.simple_tag
def dashboard_breadcrumb(current_page, **kwargs):
    """Generate breadcrumb navigation for dashboard pages"""
    breadcrumbs = []

    # Home/Dashboard link
    breadcrumbs.append({
        'title': 'داشبورد',
        'url': reverse('dashboard:student-dashboard'),
        'active': current_page == 'dashboard'
    })

    if current_page == 'course':
        course_id = kwargs.get('course_id')
        if course_id:
            breadcrumbs.append({
                'title': 'درس',
                'url': reverse('dashboard:dashboard-course', args=[course_id]),
                'active': False
            })

    elif current_page == 'lesson':
        course_id = kwargs.get('course_id')
        lesson_id = kwargs.get('lesson_id')
        if course_id and lesson_id:
            breadcrumbs.append({
                'title': 'درس',
                'url': reverse('dashboard:dashboard-course', args=[course_id]),
                'active': False
            })
            breadcrumbs.append({
                'title': 'جزء درسی',
                'url': reverse('dashboard:dashboard-lesson', args=[lesson_id]),
                'active': True
            })

    html = '<nav aria-label="breadcrumb"><ol class="breadcrumb">'
    for crumb in breadcrumbs:
        if crumb['active']:
            html += f'<li class="breadcrumb-item active" aria-current="page">{crumb["title"]}</li>'
        else:
            html += f'<li class="breadcrumb-item"><a href="{crumb["url"]}">{crumb["title"]}</a></li>'
    html += '</ol></nav>'

    return mark_safe(html)


@register.simple_tag
def part_type_icon(part_type):
    """Get icon class for part type"""
    icons = {
        'Vocabulary': 'fas fa-book',
        'Grammar': 'fas fa-language',
        'Writing': 'fas fa-pen',
        'Listening': 'fas fa-headphones',
        'Conversation': 'fas fa-comments',
        'Question': 'fas fa-question-circle',
        'Vocabulary Exercise': 'fas fa-list',
        'Word Pronunciation': 'fas fa-microphone',
        'Reading': 'fas fa-book-open',
        'Test': 'fas fa-clipboard-check'
    }
    return icons.get(part_type, 'fas fa-cog')


@register.simple_tag
def part_type_color(part_type):
    """Get color class for part type"""
    colors = {
        'Vocabulary': 'primary',
        'Grammar': 'success',
        'Writing': 'info',
        'Listening': 'warning',
        'Conversation': 'danger',
        'Question': 'secondary',
        'Vocabulary Exercise': 'teal',
        'Word Pronunciation': 'pink',
        'Reading': 'purple',
        'Test': 'dark'
    }
    return colors.get(part_type, 'secondary')


@register.simple_tag
def progress_percentage(progress, total):
    """Calculate progress percentage"""
    if total == 0:
        return 0
    return min(100, max(0, (progress / total) * 100))


@register.simple_tag
def format_duration(seconds):
    """Format duration in seconds to human readable format"""
    if seconds < 60:
        return f"{seconds} ثانیه"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{minutes}:{remaining_seconds:02d} دقیقه"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}:{minutes:02d} ساعت"


@register.simple_tag
def enrollment_status_badge(status):
    """Get badge class for enrollment status"""
    badges = {
        'active': 'badge-success',
        'completed': 'badge-primary',
        'cancelled': 'badge-danger'
    }
    return badges.get(status, 'badge-secondary')


@register.simple_tag
def score_badge(score):
    """Get badge class for score"""
    if score >= 90:
        return 'badge-success'
    elif score >= 70:
        return 'badge-warning'
    elif score >= 50:
        return 'badge-info'
    else:
        return 'badge-danger'


@register.filter
def persian_number(value):
    """Convert English numbers to Persian numbers"""
    english_to_persian = {
        '0': '۰',
        '1': '۱',
        '2': '۲',
        '3': '۳',
        '4': '۴',
        '5': '۵',
        '6': '۶',
        '7': '۷',
        '8': '۸',
        '9': '۹'
    }

    if value is None:
        return ''

    persian_str = str(value)
    for eng, per in english_to_persian.items():
        persian_str = persian_str.replace(eng, per)

    return persian_str


@register.filter
def to_persian_date(date):
    """Convert date to Persian date format"""
    if not date:
        return ''

    # Simple conversion - in production you'd use jalali library
    return date.strftime('%Y/%m/%d')


@register.filter
def tojson(value):
    """Convert Python object to JSON string"""
    return json.dumps(value)


@register.simple_tag
def get_part_url(part):
    """Get appropriate URL for a part based on its type"""
    from django.urls import reverse

    url_names = {
        'Vocabulary': 'course:vocabulary_practice',
        'Grammar': 'course:grammar_practice',
        'Writing': 'course:writing_practice',
        'Listening': 'course:listening_practice',
        'Reading': 'course:reading_practice',
        'Conversation': 'course:conversation_practice',
        'Question': 'course:question_assessment',
        'Vocabulary Exercise': 'course:vocabulary_exercise',
        'Word Pronunciation': 'course:word_pronunciation',
        # Note: Test part type doesn't have URL patterns yet
        # They will be handled when those views are implemented
    }

    url_name = url_names.get(part.type_part)
    if url_name:
        try:
            return reverse(url_name, args=[part.id])
        except:
            # If URL reversal fails, return dashboard
            return '#'
    return '#'


@register.simple_tag
def get_course_progress_stats(course, user):
    """Get progress statistics for a course"""
    from apps.assessment.models import ProgressTracker
    from django.db.models import Count, Avg

    total_parts = course.lessons.aggregate(
        total=Count('parts')
    )['total'] or 0

    if total_parts == 0:
        return {
            'total_parts': 0,
            'completed_parts': 0,
            'completion_rate': 0,
            'average_score': 0
        }

    completed_parts = ProgressTracker.objects.filter(
        user=user,
        part__lesson__course=course,
        completed=True
    ).count()

    average_score = ProgressTracker.objects.filter(
        user=user,
        part__lesson__course=course
    ).aggregate(Avg('score'))['score__avg'] or 0

    return {
        'total_parts': total_parts,
        'completed_parts': completed_parts,
        'completion_rate': (completed_parts / total_parts) * 100,
        'average_score': average_score
    }
