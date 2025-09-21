from django.urls import path
from apps.dashboard import views

app_name = 'dashboard'

urlpatterns = [
    # Main Dashboard Views
    path('', views.StudentDashboardView.as_view(), name='student-dashboard'),
    path('lesson/<int:lesson_id>/', views.DashboardLessonView.as_view(), name='dashboard-lesson'),
    path('course/<int:course_id>/', views.DashboardCourseView.as_view(), name='dashboard-course'),
    path('resume/', views.StudentCourseResumeView.as_view(), name='student-course-resume'),

    # Student Management Views
    path('edit-profile/', views.StudentEditProfileView.as_view(), name='student-edit-profile'),
    path('course-list/', views.StudentCourseListView.as_view(), name='student-course-list'),
    path('bookmarks/', views.StudentBookmarkView.as_view(), name='student-bookmark'),
    path('subscription/', views.StudentSubscriptionView.as_view(), name='student-subscription'),
    path('payment-info/', views.StudentPaymentInfoView.as_view(), name='student-payment-info'),
    path('progress/', views.ProgressOverviewView.as_view(), name='progress-overview'),
    path('progress/part/<int:part_id>/', views.PartProgressView.as_view(), name='part-progress'),

]
