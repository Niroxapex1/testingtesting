from django import forms
from django.contrib.auth.forms import UserCreationForm
from apps.account.models import CustomUser

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    age = forms.IntegerField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'age', 'phone_number', 'password1', 'password2')

class SignInForm(forms.Form):
    identifier = forms.CharField(
        max_length=255,
        help_text='Enter your email, phone number, or username'
    )
    password = forms.CharField(widget=forms.PasswordInput())

    def clean_identifier(self):
        identifier = self.cleaned_data.get('identifier')
        # Check if identifier exists as email, phone, or username
        user = None
        if '@' in identifier:
            try:
                user = CustomUser.objects.get(email=identifier)
            except CustomUser.DoesNotExist:
                pass
        else:
            try:
                user = CustomUser.objects.get(phone_number=identifier)
            except CustomUser.DoesNotExist:
                try:
                    user = CustomUser.objects.get(username=identifier)
                except CustomUser.DoesNotExist:
                    pass
        
        if not user:
            raise forms.ValidationError('No account found with this email, phone number, or username.')
        return identifier