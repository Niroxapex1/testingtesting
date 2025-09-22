from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.views.generic import FormView
from django.urls import reverse_lazy
from django.contrib.auth.views import LoginView
from django.views import View
from apps.account.forms import SignUpForm, SignInForm
from apps.account.models import CustomUser

class SignUpView(FormView):
    template_name = 'accounts/sign-up.html'
    form_class = SignUpForm
    success_url = reverse_lazy('home:home')

    def form_valid(self, form):
        try:
            user = form.save(commit=False)

            # Set age group based on age
            if user.age < 13:
                user.age_group = 'child'
            elif 13 <= user.age <= 18:
                user.age_group = 'teen'
            else:
                user.age_group = 'adult'

            # Set a default level for new users
            user.level = 'beginner'

            user.save()

            # Create SignupModel entry
            from apps.account.models import SignupModel
            SignupModel.objects.create(user=user)

            # Log the user in immediately after signup
            login(self.request, user)
            messages.success(self.request, 'حساب کاربری با موفقیت ایجاد شد!')
            return super().form_valid(form)
        except Exception as e:
            messages.error(self.request, f'خطا در ایجاد حساب کاربری: {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f'{field}: {error}')
        return super().form_invalid(form)

class SignInView(FormView):
    template_name = 'accounts/sign-in.html'
    form_class = SignInForm
    success_url = reverse_lazy('home:home')

    def form_valid(self, form):
        identifier = form.cleaned_data['identifier']
        password = form.cleaned_data['password']

        # Try to find user by identifier
        user = None
        if '@' in identifier:
            try:
                user_obj = CustomUser.objects.get(email=identifier)
                user = authenticate(username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        else:
            # Try phone number first, then username
            try:
                user_obj = CustomUser.objects.get(phone_number=identifier)
                user = authenticate(username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                try:
                    user = authenticate(username=identifier, password=password)
                except CustomUser.DoesNotExist:
                    pass

        if user is not None:
            login(self.request, user)
            messages.success(self.request, 'ورود موفقیت آمیز!')
            return super().form_valid(form)
        else:
            messages.error(self.request, 'نام کاربری/ایمیل/شماره تلفن یا رمز عبور نامعتبر است.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f'{field}: {error}')
        return super().form_invalid(form)


class LogoutView(View):
    """Logout view"""

    def get(self, request):
        """Logout user and redirect to home"""
        logout(request)
        messages.success(request, 'با موفقیت خارج شدید.')
        return redirect('home:home')
