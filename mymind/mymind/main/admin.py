from django.contrib import admin
from .models import Category, Tag
from .models import Category, Tag, Idea, Comment, Like, Profile

admin.site.register(Idea)
admin.site.register(Comment)
admin.site.register(Like)
admin.site.register(Profile)
admin.site.register(Category)
admin.site.register(Tag)
