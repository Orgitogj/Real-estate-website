from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render

from ...forms import CommentForm
from ...http import page_meta
from ...models import Post, PostCategory


def _paginate(request, queryset, per_page=9):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


def blog_list(request):
    posts = Post.objects.filter(status='published').select_related('author', 'category')

    category_slug = request.GET.get('category', '')
    search = request.GET.get('q', '').strip()

    if category_slug:
        posts = posts.filter(category__slug=category_slug)
    if search:
        posts = posts.filter(
            Q(title__icontains=search) |
            Q(body__icontains=search) |
            Q(excerpt__icontains=search)
        )

    return render(request, 'public/blog_list.html', {
        'page_obj':   _paginate(request, posts),
        'categories': PostCategory.objects.all(),
        'active_cat': category_slug,
        'q':          search,
        'total':      posts.count(),
    })


def blog_category(request, slug):
    category = get_object_or_404(PostCategory, slug=slug)
    posts = Post.objects.filter(status='published', category=category).select_related('author')

    return render(request, 'public/blog_list.html', {
        'page_obj':   _paginate(request, posts),
        'categories': PostCategory.objects.all(),
        'active_cat': slug,
        'category':   category,
        'total':      posts.count(),
    })


def blog_detail(request, slug):
    post = get_object_or_404(
        Post.objects.select_related('author', 'category'), slug=slug, status='published',
    )
    Post.objects.filter(pk=post.pk).update(views=F('views') + 1)

    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.approved = False
        comment.ip_address = request.META.get('REMOTE_ADDR')
        comment.save()
        messages.success(request, 'Komenti u dërgua dhe pret miratimin.')
        return redirect('blog_detail', slug=slug)

    comments = post.comments.filter(approved=True)

    return render(request, 'public/blog_detail.html', {
        'post':           post,
        'comments':       comments,
        'comments_count': comments.count(),
        'form':           form,
        'related': (
            Post.objects.filter(status='published', category=post.category)
            .exclude(pk=post.pk)[:3]
        ),
        **page_meta(
            request,
            title=post.title,
            description=post.excerpt or post.body,
            image_url=post.image.url if post.image else None,
            kind='article',
        ),
    })
