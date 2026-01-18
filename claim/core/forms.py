from django import forms
from .models import LostFoundItem
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Profile

class LostFoundItemForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'placeholder': 'dd-mm-yyyy', 'class': 'form-control'}),
        input_formats=['%Y-%m-%d', '%d-%m-%Y'],
    )
    
    type = forms.ChoiceField(
        choices=[('', 'Select Type')] + LostFoundItem.ITEM_TYPES,
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    category = forms.ChoiceField(
        choices=[('', 'Select Category')] + LostFoundItem.ITEM_CATEGORIES,
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = LostFoundItem
        fields = ['title', 'type', 'description', 'category', 'date', 'location', 'contact_email', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Short title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Provide a detailed description of the item...', 'rows': 4}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Where did you lose/find this item?'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your.email@example.com'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'image': 'Upload Image (Optional)',
        }


class UserRegistrationForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100, required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    college_institution = forms.CharField(max_length=255, required=True)
    password = forms.CharField(widget=forms.PasswordInput)
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'full_name', 'phone_number', 'college_institution']

    def save(self, commit=True):
        # Save the User instance
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            Profile.objects.update_or_create(
                user=user,
                defaults={
                    'full_name': self.cleaned_data['full_name'],
                    'phone_number': self.cleaned_data['phone_number'],
                    'college_institution': self.cleaned_data['college_institution']
                }
            )
        return user
