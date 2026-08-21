from django import forms

from ..models import Comment, Post, PostCategory
from . import widgets as w


class PostForm(forms.ModelForm):

    class Meta:
        model = Post
        fields = ['title', 'category', 'author', 'image', 'excerpt', 'body', 'status']
        widgets = {
            'title':    w.text('Titulli i artikullit'),
            'category': w.select(),
            'author':   w.select(),
            'image':    w.file(accept='image/*'),
            'excerpt':  w.textarea('Përshkrim i shkurtër…', rows=3),
            'body':     w.textarea('Përmbajtja e artikullit…', rows=14),
            'status':   w.select(),
        }
        labels = {
            'title': 'Titulli *', 'category': 'Kategoria', 'author': 'Autori',
            'image': 'Imazhi kryesor', 'excerpt': 'Përshkrimi i shkurtër',
            'body': 'Përmbajtja *', 'status': 'Statusi',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].required = False
        self.fields['author'].required = False


class PostCategoryForm(forms.ModelForm):

    class Meta:
        model = PostCategory
        fields = ['name']
        widgets = {'name': w.text('Emri i kategorisë')}
        labels = {'name': 'Emri *'}


class CommentForm(forms.ModelForm):

    website = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Comment
        fields = ['name', 'email', 'body']
        widgets = {
            'name':  w.text('Emri juaj'),
            'email': w.email('email@shembull.com'),
            'body':  w.textarea('Komenti juaj…', rows=4),
        }
        labels = {'name': 'Emri *', 'email': 'Email *', 'body': 'Komenti *'}

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise forms.ValidationError('Spam i zbuluar.')
        return ''

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError('Emri duhet të jetë të paktën 2 karaktere.')
        return name

    def clean_body(self):
        body = self.cleaned_data.get('body', '').strip()
        if len(body) < 5:
            raise forms.ValidationError('Komenti është shumë i shkurtër.')
        if len(body) > 1000:
            raise forms.ValidationError('Komenti nuk mund të jetë më i gjatë se 1000 karaktere.')
        return body
