from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password

from .models import Idea, Comment, Profile, Category, Tag

MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 MB


class IdeaForm(forms.ModelForm):
    # Поле для ввода тегов свободной строкой. Не модельное поле, поэтому в Meta не включаем его.
    tags_input = forms.CharField(
        required=False,
        label='Хэштеги (через запятую или пробел)',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '#python, #django или python django'
        })
    )

    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label='Без категории',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Idea
        fields = ['title', 'text', 'category']  # tags убрали: используем tags_input
        labels = {
            'title': '',
            'text': '',
            'category': 'Категория',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Заголовок идеи'
            }),
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Опишите свою идею...',
                'rows': 5
            }),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        labels = {'text': ''}
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Напишите комментарий...'
            }),
        }


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=False, label="Имя")
    last_name = forms.CharField(max_length=30, required=False, label="Фамилия")
    email = forms.EmailField(required=True, help_text="Введите корректный email")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Добавляем классы к виджетам (шаблон использует add_class, но лишний класс не помешает)
        for field_name, field in self.fields.items():
            existing = field.widget.attrs.get('class', '')
            # добавляем form-control, но не затираем, если уже есть
            if 'form-control' not in existing:
                field.widget.attrs['class'] = (existing + ' form-control').strip()
        # убираем стандартные help_text
        self.fields['username'].help_text = None
        self.fields['password1'].help_text = None
        self.fields['password2'].help_text = None

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже зарегистрирован.")
        return email

    def clean_password2(self):
        """
        Проверяем совпадение паролей и запускаем валидаторы пароля.
        Любые ошибки валидаторов покажем пользователю (список сообщений).
        """
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")

        if not password1 or not password2:
            return password2

        if password1 != password2:
            raise forms.ValidationError("Пароли не совпадают.")

        try:
            # Передаём user=None, чтобы валидатор похожести не использовал данные пользователя.
            # (Главную настройку хорошo сделать в settings.py — исключить username/email.)
            validate_password(password2, user=None)
        except DjangoValidationError as exc:
            # exc.messages — список сообщений валидаторов
            raise forms.ValidationError(list(exc.messages))

        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=30,
        required=False,
        label='Имя',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ваше имя'
        })
    )
    last_name = forms.CharField(
        max_length=30,
        required=False,
        label='Фамилия',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ваша фамилия'
        })
    )

    class Meta:
        model = Profile
        fields = ['first_name', 'last_name', 'bio', 'avatar']
        widgets = {
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Коротко о себе...'
            }),
            'avatar': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if not avatar:
            return avatar
        content_type = getattr(avatar, 'content_type', None)
        if content_type and not content_type.startswith('image/'):
            raise forms.ValidationError("Загруженный файл не является изображением.")
        if avatar.size > MAX_AVATAR_SIZE:
            raise forms.ValidationError("Размер файла слишком большой (макс. 2 MB).")
        return avatar

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        if commit:
            user.save()
            profile.save()
        return profile
