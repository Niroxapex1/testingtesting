from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import logout
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import models
from django.utils import timezone
from apps.course.models import (
    LessonsModel, PartsModel, TrainingsModel, QuestionsModel, CoursesModel, CourseEnrollment
)
from apps.assessment.models import ProgressTracker,AssessmentModel


class StudentDashboardView(LoginRequiredMixin, View):
    """Main student dashboard view"""

    def get(self, request):
        """Render student dashboard template"""
        # Get all courses the student is enrolled in (courses they bought)
        enrollments = CourseEnrollment.objects.filter(
            student=request.user,
            status='active'
        ).select_related('course').order_by('-enrolled_at')

        # Get courses from enrollments
        courses = [enrollment.course for enrollment in enrollments]

        # Calculate overall statistics using new assessment system
        total_assessments = 0
        completed_assessments = 0
        average_score = 0

        # Get user's level if they completed assessment
        try:
            from apps.assessment.models import UserLevel
            user_level = UserLevel.objects.get(user=request.user)
            average_score = 75  # Sample score based on level
            completed_assessments = 1
            user_level_text = user_level.level
        except UserLevel.DoesNotExist:
            user_level = None
            user_level_text = 'Not determined'

        overall_stats = {
            'completion_rate': 100 if user_level else 0,
            'average_score': average_score,
            'total_parts': 1,  # Assessment counts as one major milestone
            'completed_parts': 1 if user_level else 0,
            'total_courses': len(courses),
            'user_level': user_level_text
        }

        context = {
            'enrollments': enrollments,
            'courses': courses,
            'overall_stats': overall_stats,
            'user_level': user_level,
            'user': request.user
        }

        return render(request, 'dashboard/student-dashboard.html', context)


class DashboardLessonView(LoginRequiredMixin, View):
    """Dashboard lesson view"""

    def get(self, request, lesson_id):
        """Render dashboard lesson template"""
        lesson = get_object_or_404(LessonsModel, id=lesson_id)

        # Check if user is enrolled in this course
        try:
            enrollment = CourseEnrollment.objects.get(
                student=request.user,
                course=lesson.course,
                status='active'
            )
        except CourseEnrollment.DoesNotExist:
            return HttpResponse("Unauthorized - Please enroll in this course first", status=403)

        # Get parts for this lesson
        parts = PartsModel.objects.filter(lesson=lesson).order_by('order')

        # Get progress for each part using the new hierarchical system
        parts_with_progress = []
        for part in parts:
            # Use ProgressTracker's methods to get or calculate progress
            progress, created = ProgressTracker.get_or_create_part_progress(
                user=request.user,
                part=part
            )

            part_info = self._get_part_info(part)

            parts_with_progress.append({
                'part': part,
                'progress': {
                    'completed': progress.completed,
                    'score': progress.score,
                    'progress_percentage': progress.progress_percentage,
                    'last_activity': progress.last_activity.isoformat() if progress.last_activity else None
                } if progress else None,
                'info': part_info
            })

        context = {
            'lesson': lesson,
            'parts_with_progress': parts_with_progress,
            'user': request.user
        }

        return render(request, 'dashboard/lesson.html', context)

    def _get_part_info(self, part):
        """Get part-specific information for dashboard display"""
        part_type = part.type_part

        if part_type == 'Vocabulary':
            return {
                'icon': 'vocabulary',
                'description': 'تمرین واژگان با ارزیابی تلفظ',
                'color': 'blue',
                'url_name': 'course:vocabulary_practice'
            }
        elif part_type == 'Grammar':
            return {
                'icon': 'grammar',
                'description': 'تمرین گرامر با آزمون',
                'color': 'green',
                'url_name': 'course:grammar_practice'
            }
        elif part_type == 'Writing':
            return {
                'icon': 'writing',
                'description': 'تمرین نوشتن با ارزیابی هوش مصنوعی',
                'color': 'purple',
                'url_name': 'course:writing_practice'
            }
        elif part_type == 'Listening':
            return {
                'icon': 'listening',
                'description': 'تمرین شنیداری با پخش صدا',
                'color': 'orange',
                'url_name': 'course:listening_practice'
            }
        elif part_type == 'Reading':
            return {
                'icon': 'book-open',
                'description': 'تمرین خواندن با درک مطلب',
                'color': 'cyan',
                'url_name': 'course:reading_practice'
            }
        elif part_type == 'Conversation':
            return {
                'icon': 'conversation',
                'description': 'تمرین مکالمه با هوش مصنوعی',
                'color': 'red',
                'url_name': 'course:conversation_practice'
            }
        elif part_type == 'Question':
            return {
                'icon': 'question',
                'description': 'ارزیابی سوالات متنوع',
                'color': 'yellow',
                'url_name': 'course:question_assessment'
            }
        elif part_type == 'Vocabulary Exercise':
            return {
                'icon': 'vocabulary-exercise',
                'description': 'تمرین واژگان با سوالات',
                'color': 'teal',
                'url_name': 'course:vocabulary_exercise'
            }
        elif part_type == 'Word Pronunciation':
            return {
                'icon': 'pronunciation',
                'description': 'تمرین تلفظ کلمات',
                'color': 'pink',
                'url_name': 'course:word_pronunciation'
            }
        else:
            return {
                'icon': 'default',
                'description': 'تمرین عمومی',
                'color': 'gray',
                'url_name': None
            }


class DashboardCourseView(LoginRequiredMixin, View):
    """Dashboard course view"""

    def get(self, request, course_id):
        """Render dashboard course template"""
        course = get_object_or_404(CoursesModel, id=course_id)

        # Check if user is enrolled in this course
        try:
            enrollment = CourseEnrollment.objects.get(
                student=request.user,
                course=course,
                status='active'
            )
        except CourseEnrollment.DoesNotExist:
            return HttpResponse("Unauthorized - Please enroll in this course first", status=403)

        # Get lessons for this course
        lessons = LessonsModel.objects.filter(course=course).order_by('order')

        # Get progress for each lesson using the hierarchical ProgressTracker system
        lessons_with_progress = []
        for lesson in lessons:
            # Use the reverse relationship properly (PartsModel has lesson foreign key)
            total_parts = lesson.parts.count() if hasattr(lesson, 'parts') else 0

            # Calculate completed parts directly from progress trackers
            completed_parts_count = ProgressTracker.objects.filter(
                user=request.user,
                part__lesson=lesson,  # Use the proper relationship lookup
                completed=True
            ).count()

            # Calculate completion rate
            completion_rate = (completed_parts_count / total_parts * 100) if total_parts > 0 else 0

            lessons_with_progress.append({
                'lesson': lesson,
                'total_parts': total_parts,
                'completed_parts': completed_parts_count,
                'completion_rate': completion_rate,
                'lesson_progress': {
                    'completed': completion_rate >= 100,
                    'score': min(100, completion_rate),
                    'progress_percentage': completion_rate
                }
            })

        context = {
            'course': course,
            'lessons_with_progress': lessons_with_progress,
            'user': request.user
        }

        return render(request, 'dashboard/dashboard-lesson.html', context)


class StudentCourseResumeView(LoginRequiredMixin, View):
    """Resume course where student left off"""

    def get(self, request):
        """Redirect to the most recent incomplete part or first part of first course"""
        # Until actual progress tracking is implemented, just redirect to dashboard
        # Future implementation will need a proper progress tracking model with part relationships

        # Get the first enrolled course
        first_enrollment = CourseEnrollment.objects.filter(
            student=request.user,
            status='active'
        ).select_related('course').first()

        if first_enrollment:
            # Redirect to course dashboard - user can choose lessons from there
            return redirect('dashboard:dashboard-course', course_id=first_enrollment.course.id)

        # If no enrolled courses, go to main dashboard
        return redirect('dashboard:student-dashboard')


class StudentEditProfileView(LoginRequiredMixin, View):
    """Student profile editing view"""

    def get(self, request):
        """Render student profile edit template"""
        context = {
            'user': request.user
        }
        return render(request, 'dashboard/student-edit-profile.html', context)

    def post(self, request):
        """Handle profile update form submission"""
        from django.contrib import messages

        try:
            user = request.user

            # Update basic fields
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.email = request.POST.get('email', user.email)

            # Handle phone number if it exists in the model
            if hasattr(user, 'phone_number'):
                user.phone_number = request.POST.get('phone_number', user.phone_number)

            # Handle profile image if uploaded
            if 'profile_image' in request.FILES:
                user.profile_image = request.FILES['profile_image']

            user.save()

            messages.success(request, 'پروفایل شما با موفقیت به‌روزرسانی شد.')
            return redirect('dashboard:student-edit-profile')

        except Exception as e:
            messages.error(request, f'خطا در به‌روزرسانی پروفایل: {str(e)}')
            return redirect('dashboard:student-edit-profile')


class StudentCourseListView(LoginRequiredMixin, View):
    """Student course list view"""

    def get(self, request):
        """Render student course list template"""
        # Get all courses the student is enrolled in
        enrollments = CourseEnrollment.objects.filter(
            student=request.user,
            status='active'
        ).select_related('course').order_by('-enrolled_at')

        # Get courses from enrollments
        courses = [enrollment.course for enrollment in enrollments]

        context = {
            'enrollments': enrollments,
            'courses': courses,
            'user': request.user
        }
        return render(request, 'dashboard/student-course-list.html', context)


class StudentBookmarkView(LoginRequiredMixin, View):
    """Student bookmarks view"""

    def get(self, request):
        """Render student bookmarks template"""
        context = {
            'user': request.user
        }
        return render(request, 'dashboard/student-bookmark.html', context)


class StudentSubscriptionView(LoginRequiredMixin, View):
    """Student subscription view"""

    def get(self, request):
        """Render student subscription template"""
        context = {
            'user': request.user
        }
        return render(request, 'dashboard/student-subscription.html', context)


class StudentPaymentInfoView(LoginRequiredMixin, View):
    """Student payment information view"""

    def get(self, request):
        """Render student payment info template"""
        context = {
            'user': request.user
        }
        return render(request, 'dashboard/student-payment-info.html', context)


class LevelDeterminationRedirectView(LoginRequiredMixin, View):
    """Redirect to level determination assessment"""

    def get(self, request):
        """Redirect to level determination page"""
        return redirect('assessments:determine_level')


class ProgressOverviewView(LoginRequiredMixin, View):
    """Progress overview page"""

    def get(self, request):
        """Render progress overview template"""
        try:
            # Get progress data from AI API
            import requests
            response = requests.get('http://localhost:8000/api/users/me/progress/', timeout=10)
            if response.status_code == 200:
                progress_data = response.json().get('progress', {})
            else:
                progress_data = {
                    'courses': [],
                    'lessons': [],
                    'parts': [],
                    'overall_score': 0
                }
        except:
            # Fallback if API is not available
            progress_data = {
                'courses': [],
                'lessons': [],
                'parts': [],
                'overall_score': 0
            }

        context = {
            'courses': progress_data.get('courses', []),
            'recent_parts': progress_data.get('parts', [])[:6],  # Last 6 parts
            'overall_stats': {
                'completion_rate': 0,
                'average_score': progress_data.get('overall_score', 0),
                'total_parts': len(progress_data.get('parts', [])),
                'completed_parts': len([p for p in progress_data.get('parts', []) if p.get('completed', False)])
            }
        }

        return render(request, 'progress/overview.html', context)


class PartProgressView(LoginRequiredMixin, View):
    """Individual part progress page"""

    def get(self, request, part_id):
        """Render part progress template"""
        try:
            part = get_object_or_404(PartsModel, id=part_id)

            # Check if user has access to this part
            if not self._user_has_access(request.user, part):
                return HttpResponse("Unauthorized - Please enroll in this course first", status=403)

            # Get progress history from AI API
            import requests
            response = requests.get(f'http://localhost:8000/api/users/me/part/{part_id}/history/', timeout=10)
            if response.status_code == 200:
                history_data = response.json().get('history', {})
            else:
                history_data = {
                    'assessments': [],
                    'pronunciation_attempts': []
                }

        except Exception as e:
            history_data = {
                'assessments': [],
                'pronunciation_attempts': []
            }

        context = {
            'part': part,
            'history': history_data
        }

        return render(request, 'progress/part-progress.html', context)

    def _user_has_access(self, user, part):
        """Check if user has access to the part"""
        from apps.course.models import CourseEnrollment
        try:
            CourseEnrollment.objects.get(
                student=user,
                course=part.lesson.course,
                status='active'
            )
            return True
        except CourseEnrollment.DoesNotExist:
            return False
