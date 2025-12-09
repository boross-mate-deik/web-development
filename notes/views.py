from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash, get_user_model
from django.contrib import messages
from .models import Note, Tag
from django import forms

User = get_user_model()


class SignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username')

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get("password")
        pw2 = cleaned.get("password2")
        if pw and pw2 and pw != pw2:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned


class LoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get("username")
        password = cleaned.get("password")
        if username and password:
            user = authenticate(username=username, password=password)
            if user is None:
                raise forms.ValidationError("Invalid username or password.")
        return cleaned


def render_with_sidebar(request, template, context=None):
    if context is None:
        context = {}
    if request.user.is_authenticated:
        context['sidebar_tags'] = Tag.objects.filter(user=request.user)
    else:
        context['sidebar_tags'] = []
    return render(request, template, context)


def landing_view(request):
    if request.user.is_authenticated:
        return redirect('notes:home')
    return render_with_sidebar(request, 'notes/landing.html')


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('notes:home')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            login(request, user)
            return redirect('notes:home')
    else:
        form = SignUpForm()
    return render_with_sidebar(request, 'notes/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('notes:home')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password']
            )
            if user:
                login(request, user)
                return redirect('notes:home')
        else:
            messages.error(request, "Invalid login credentials.")
    else:
        form = LoginForm()
    return render_with_sidebar(request, 'notes/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('notes:landing')


@login_required
def home_view(request):
    tag_id = request.GET.get('tag')
    if tag_id:
        notes_qs = Note.objects.filter(user=request.user, tags__id=tag_id, recycled=False).distinct()
    else:
        notes_qs = Note.objects.filter(user=request.user, recycled=False)
    tags = Tag.objects.filter(user=request.user)
    return render_with_sidebar(request, 'notes/home.html', {'notes': notes_qs, 'tags': tags})


@login_required
def create_note_view(request):
    tags = Tag.objects.filter(user=request.user)
    if request.method == 'POST':
        title = request.POST.get('title', '')
        content = request.POST.get('content', '')
        tag_ids = request.POST.getlist('tags')
        note = Note.objects.create(user=request.user, title=title, content=content)
        if tag_ids:
            note.tags.set(Tag.objects.filter(id__in=tag_ids, user=request.user))
        return redirect('notes:home')
    return render_with_sidebar(request, 'notes/create_note.html', {'tags': tags})


@login_required
def note_view(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    tags = Tag.objects.filter(user=request.user)
    if request.method == 'POST':
        note.title = request.POST.get('title', '')
        note.content = request.POST.get('content', '')
        tag_ids = request.POST.getlist('tags')
        note.save()
        note.tags.set(Tag.objects.filter(id__in=tag_ids, user=request.user))
        return redirect('notes:home')
    return render_with_sidebar(request, 'notes/note_view.html', {'note': note, 'tags': tags})


@login_required
def recycle_note_view(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    if request.method == 'POST':
        note.recycled = not note.recycled
        note.save()
        return redirect('notes:home')
    return render_with_sidebar(request, 'notes/confirm_recycle.html', {'note': note})


@login_required
def delete_note_view(request, note_id):
    note = get_object_or_404(Note, id=note_id, user=request.user)
    if request.method == 'POST':
        note.delete()
        messages.success(request, "Note deleted permanently.")
        return redirect('notes:recycle_bin')
    return render_with_sidebar(request, 'notes/confirm_delete_note.html', {'note': note})


@login_required
def create_tag_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, "Tag name cannot be empty.")
        elif Tag.objects.filter(user=request.user, name=name).exists():
            messages.error(request, "You already have a tag with that name.")
        else:
            Tag.objects.create(user=request.user, name=name)
            return redirect('notes:home')
    return render_with_sidebar(request, 'notes/create_tag.html')


@login_required
def tag_view(request, tag_id):
    tag = get_object_or_404(Tag, id=tag_id, user=request.user)
    if request.method == 'POST' and 'rename' in request.POST:
        new_name = request.POST.get('name', '').strip()
        if not new_name:
            messages.error(request, "Tag name cannot be empty.")
        elif Tag.objects.filter(user=request.user, name=new_name).exclude(id=tag_id).exists():
            messages.error(request, "You already have a tag with that name.")
        else:
            tag.name = new_name
            tag.save()
            messages.success(request, "Tag renamed successfully.")
            return redirect('notes:tag_view', tag_id=tag_id)
    notes_qs = Note.objects.filter(user=request.user, tags=tag, recycled=False)
    tags = Tag.objects.filter(user=request.user)
    return render_with_sidebar(request, 'notes/tag_view.html', {'tag': tag, 'notes': notes_qs, 'tags': tags})


@login_required
def delete_tag_view(request, tag_id):
    tag = get_object_or_404(Tag, id=tag_id, user=request.user)
    if request.method == 'POST':
        tag.delete()
        messages.success(request, "Tag deleted.")
        return redirect('notes:home')
    return render_with_sidebar(request, 'notes/confirm_delete_tag.html', {'tag': tag})


@login_required
def recycle_bin_view(request):
    notes_qs = Note.objects.filter(user=request.user, recycled=True)
    return render_with_sidebar(request, 'notes/recycle_bin.html', {'notes': notes_qs})


@login_required
def profile_view(request):
    if request.method == 'POST':
        u = request.user
        u.first_name = request.POST.get('first_name', '')
        u.last_name = request.POST.get('last_name', '')
        new_username = request.POST.get('username', '').strip()
        if new_username and new_username != u.username:
            if User.objects.filter(username=new_username).exists():
                messages.error(request, "Username already taken.")
            else:
                u.username = new_username
        u.save()
        messages.success(request, "Profile updated.")
    return render_with_sidebar(request, 'notes/profile.html')


@login_required
def change_password_view(request):
    if request.method == 'POST':
        old = request.POST.get('old_password')
        new1 = request.POST.get('new_password')
        new2 = request.POST.get('new_password2')
        if not request.user.check_password(old):
            messages.error(request, "Old password incorrect.")
        elif new1 != new2:
            messages.error(request, "New passwords do not match.")
        else:
            request.user.set_password(new1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Password changed.")
            return redirect('notes:profile')
    return render_with_sidebar(request, 'notes/change_password.html')


@login_required
def delete_profile_view(request):
    if request.method == 'POST':
        request.user.delete()
        messages.success(request, "Your account has been deleted.")
        return redirect('notes:landing')
    return render_with_sidebar(request, 'notes/confirm_delete_profile.html')
