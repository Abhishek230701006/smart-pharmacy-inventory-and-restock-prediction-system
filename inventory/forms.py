from django import forms
from .models import Medicine
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Sale, Medicine
from .models import Pharmacy


class MedicineForm(forms.ModelForm):
    class Meta:
        model = Medicine
        fields = ['name', 'quantity', 'expiry_date']


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ['medicine', 'quantity_sold', 'date']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'})
        }


class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    pharmacy_name = forms.CharField(max_length=100)
    address = forms.CharField(max_length=255, required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            Pharmacy.objects.create(
                user=user,
                name=self.cleaned_data['pharmacy_name'],
                address=self.cleaned_data['address']
            )
        return user