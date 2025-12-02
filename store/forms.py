from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Product, Review, Note, Rental, Profile, Address, Coupon, Category

# 🔐 User Registration Form
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

# 👤 User Update Form
class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'})
        }

# 👤 Profile Update Form
class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['profile_picture', 'address', 'birthdate', 'phone_number']
        widgets = {
            'birthdate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Enter your address'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter phone number'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'})
        }

# 📦 Product Creation Form
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'title',
            'author',
            'description',
            'preview_image',
            'digital_file',
            'category',
            'price',
            'product_type',
            'tags'
        ]

# ⭐ Review Submission Form
class ReviewForm(forms.ModelForm):
    comment = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Write your review...',
            'rows': 3
        }),
        required=False,
        label='Your Review'
    )

    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.HiddenInput(),  # Hidden, as stars are selected by radio in template
        }

# 📝 Note Submission Form
class NoteForm(forms.ModelForm):
    note = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Write your personal note here...'
        }),
        label='Your Private Note'
    )

    class Meta:
        model = Note
        fields = ['note']

class RentalForm(forms.ModelForm):
    class Meta:
        model = Rental
        fields = ['return_date']
        widgets = {
            'return_date': forms.DateInput(attrs={'type': 'date'})
        }

# 🏠 Address Form (for adding multiple addresses)
class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ['label', 'line1', 'line2', 'city', 'state', 'postal_code', 'country', 'is_default']
        widgets = {
            'label': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Home / Office'}),
            'line1': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Address line 1'}),
            'line2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Address line 2 (optional)'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Postal Code'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Country'}),
        }

# 🎟️ Coupon Form (ADMIN)
class CouponForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = ['code', 'type', 'value', 'active', 'expires_at', 'max_uses', 'recurring_yearly', 'reason']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. READ10'}),
            'value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'expires_at': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'max_uses': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'recurring_yearly': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Explain why/when this coupon should be used'})
        }

# 🗂️ Category Form (ADMIN)
class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Fiction'}),
        }
