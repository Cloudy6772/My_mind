from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User

from .models import Idea, Comment, Like, Profile, Category, Tag
from .forms import IdeaForm, CommentForm, SignUpForm, ProfileForm


def index(request):
    sort = request.GET.get('sort', 'date')
    period = request.GET.get('period', 'all')
    category_filter = request.GET.get('category')
    tag_filter = request.GET.get('tag')

    ideas = Idea.objects.all().select_related('author', 'category').prefetch_related('tags', 'comments')

    if category_filter:
        ideas = ideas.filter(category__name=category_filter)
    if tag_filter:
        ideas = ideas.filter(tags__name=tag_filter)

    now = timezone.now()
    if period == 'day':
        ideas = ideas.filter(created_at__gte=now - timedelta(days=1))
    elif period == 'week':
        ideas = ideas.filter(created_at__gte=now - timedelta(days=7))
    elif period == 'month':
        ideas = ideas.filter(created_at__gte=now - timedelta(days=30))

    if sort == 'top':
        ideas = ideas.annotate(num_likes=Count('likes', filter=Q(likes__value='like'))).order_by('-num_likes', '-created_at')
    else:
        ideas = ideas.order_by('-created_at')

    paginator = Paginator(ideas, 3)
    page = request.GET.get('page')
    ideas = paginator.get_page(page)

    context = {
        'ideas': ideas,
        'sort': sort,
        'period': period,
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'selected_category': category_filter,
        'selected_tag': tag_filter,
    }
    return render(request, 'main/index.html', context)


def detail(request, idea_id):
    idea = get_object_or_404(Idea, id=idea_id)
    comments = idea.comments.order_by('created_at')

    if request.method == 'POST':
        if request.user.is_authenticated:
            form = CommentForm(request.POST)
            if form.is_valid():
                comment = form.save(commit=False)
                comment.idea = idea
                comment.author = request.user
                comment.save()
                return redirect('detail', idea_id=idea.id)
        else:
            return redirect('login')
    else:
        form = CommentForm() if request.user.is_authenticated else None

    return render(request, 'main/detail.html', {
        'idea': idea,
        'comments': comments,
        'form': form
    })


@login_required
def add_idea(request):
    if request.method == 'POST':
        form = IdeaForm(request.POST)
        if form.is_valid():
            idea = form.save(commit=False)
            idea.author = request.user
            idea.save()

            # --- Обработка тэгов из свободного поля tags_input ---
            tags_input = form.cleaned_data.get('tags_input', '') or ''
            tag_objs = []
            if tags_input:
                # Разные варианты разделителей: запятая или пробел.
                # Сначала разделим по запятым, потом разобьём по пробелам, очистим # и лишние символы.
                parts = []
                for part in tags_input.split(','):
                    part = part.strip()
                    if not part:
                        continue
                    # если внутри есть пробелы, разделим их
                    for sub in part.split():
                        cleaned = sub.strip().lstrip('#').strip()
                        if cleaned:
                            parts.append(cleaned)

                # Удалим дубликаты, сохраним только валидные имена
                seen = set()
                clean_names = []
                for p in parts:
                    # нормализуем: можно оставить регистр как есть или привести к lower()
                    name = p
                    if name.lower() in seen:
                        continue
                    seen.add(name.lower())
                    clean_names.append(name)

                for name in clean_names:
                    tag_obj, _ = Tag.objects.get_or_create(name=name)
                    tag_objs.append(tag_obj)

            # привязываем теги (set заменит текущие связи)
            if tag_objs:
                idea.tags.set(tag_objs)
            else:
                # если тегов нет — убедимся, что связи пусты
                idea.tags.clear()

            # если в будущем нужны дополнительные действия: form.save_m2m() не требуется, т.к. мы сами set() M2M
            return redirect('index')
    else:
        form = IdeaForm()
    return render(request, 'main/add_idea.html', {'form': form})


@login_required
def delete_idea(request, idea_id):
    idea = get_object_or_404(Idea, id=idea_id, author=request.user)
    idea.delete()
    return redirect('index')


@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id, author=request.user)
    idea_id = comment.idea.id
    comment.delete()
    return redirect('detail', idea_id=idea_id)


def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


@login_required
def like_idea(request, idea_id, value):
    idea = get_object_or_404(Idea, id=idea_id)
    like, created = Like.objects.get_or_create(user=request.user, idea=idea)

    if not created and like.value == value:
        like.delete()
    else:
        like.value = value
        like.save()

    return redirect('index')


def profile_view(request, username):
    user_profile = get_object_or_404(User, username=username)
    ideas = Idea.objects.filter(author=user_profile).order_by('-created_at')

    context = {
        'profile_user': user_profile,
        'ideas': ideas,
    }
    return render(request, 'main/profile.html', context)



@login_required
def edit_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile', username=request.user.username)
    else:
        form = ProfileForm(instance=profile, user=request.user)

    return render(request, 'main/edit_profile.html', {'form': form, 'profile': profile})
