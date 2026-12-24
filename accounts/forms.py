from .models import User
from django import forms
from django.contrib.auth.forms import UserCreationForm


class KaryawanForm(forms.ModelForm):
    password_1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password_2 = forms.CharField(
        label="Konfirmasi Password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username', 'name', 'role']
        labels = {
            'username': 'Username',
            'name': "Nama",
            'role': 'Role'
        }

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get('password_1')
        password2 = cleaned.get('password_2')

        if password1 and password2 and password1 != password2:
            self.add_error(field='password_2', error="Password tidak sama")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password_1'])
        if commit:
            user.save()
        return user
