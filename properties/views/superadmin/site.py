from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ...forms import PostCategoryForm, PostForm
from ...models import (
    Agent,
    Comment,
    ContactMessage,
    JobApplication,
    Post,
    PostCategory,
    PropertyValuation,
    Testimonial,
)
from ...permissions import superadmin_required
from ...services import NotificationService


def _page(request, queryset, per_page=20):
    return Paginator(queryset, per_page).get_page(request.GET.get('page'))


def moderation_counts():
    return {
        'messages_new':     ContactMessage.objects.filter(status='new').count(),
        'testimonials_new': Testimonial.objects.filter(status=Testimonial.STATUS_PENDING).count(),
        'comments_new':     Comment.objects.filter(approved=False).count(),
        'applications_new': JobApplication.objects.filter(status='new').count(),
        'valuations_new':   PropertyValuation.objects.filter(status='new').count(),
        'posts_total':      Post.objects.count(),
    }


@superadmin_required
def hub(request):
    return render(request, 'superadmin/site/hub.html', {
        'section': 'site','counts': moderation_counts()})


@superadmin_required
def contact_messages(request):
    items = ContactMessage.objects.all()
    status = request.GET.get('status', '')
    if status in dict(ContactMessage.STATUS_CHOICES):
        items = items.filter(status=status)

    return render(request, 'superadmin/site/messages.html', {
        'section': 'messages',
        'page_obj': _page(request, items),
        'total':    items.count(),
        'statuses': ContactMessage.STATUS_CHOICES,
        'active_status': status,
    })


@superadmin_required
@require_POST
def contact_message_status(request, pk):
    item = get_object_or_404(ContactMessage, pk=pk)
    status = request.POST.get('status')
    if status in dict(ContactMessage.STATUS_CHOICES):
        item.status = status
        item.save(update_fields=['status'])
        messages.success(request, 'Statusi u përditësua.')
    return redirect('superadmin:messages')


@superadmin_required
def testimonials(request):
    items = Testimonial.objects.select_related('agent')
    status = request.GET.get('status', '')
    if status in dict(Testimonial.STATUS_CHOICES):
        items = items.filter(status=status)

    return render(request, 'superadmin/site/testimonials.html', {
        'section': 'testimonials',
        'page_obj': _page(request, items),
        'total':    items.count(),
        'statuses': Testimonial.STATUS_CHOICES,
        'active_status': status,
    })


@superadmin_required
@require_POST
def testimonial_action(request, pk, action):
    item = get_object_or_404(Testimonial, pk=pk)
    if action == 'approve':
        item.approve()
        messages.success(request, f'Testimoniali i "{item.client_name}" u aprovua.')
    elif action == 'reject':
        item.reject()
        messages.success(request, f'Testimoniali i "{item.client_name}" u refuzua.')
    elif action == 'delete':
        item.delete()
        messages.success(request, 'Testimoniali u fshi.')
    return redirect('superadmin:testimonials')


@superadmin_required
def comments(request):
    items = Comment.objects.select_related('post')
    if request.GET.get('status') == 'pending':
        items = items.filter(approved=False)

    return render(request, 'superadmin/site/comments.html', {
        'section': 'comments',
        'page_obj': _page(request, items.order_by('-created_at')),
        'total':    items.count(),
        'active_status': request.GET.get('status', ''),
    })


@superadmin_required
@require_POST
def comment_action(request, pk, action):
    item = get_object_or_404(Comment, pk=pk)
    if action == 'approve':
        item.approved = True
        item.save(update_fields=['approved'])
        messages.success(request, 'Komenti u aprovua.')
    elif action == 'delete':
        item.delete()
        messages.success(request, 'Komenti u fshi.')
    return redirect('superadmin:comments')


@superadmin_required
def applications(request):
    items = JobApplication.objects.all()
    status = request.GET.get('status', '')
    if status in dict(JobApplication.STATUS_CHOICES):
        items = items.filter(status=status)

    return render(request, 'superadmin/site/applications.html', {
        'section': 'applications',
        'page_obj': _page(request, items),
        'total':    items.count(),
        'statuses': JobApplication.STATUS_CHOICES,
        'active_status': status,
    })


@superadmin_required
@require_POST
def application_status(request, pk):
    item = get_object_or_404(JobApplication, pk=pk)
    status = request.POST.get('status')

    if status not in dict(JobApplication.STATUS_CHOICES):
        messages.error(request, 'Status i pavlefshëm.')
        return redirect('superadmin:applications')

    item.status = status
    item.save(update_fields=['status'])

    if status == 'interview':
        NotificationService.send(
            'ValorEstate — Ftesë për Intervistë',
            (
                f'Përshëndetje {item.first_name},\n\n'
                f'Aplikimi juaj për pozicionin "{item.position}" u shqyrtua me sukses '
                f'dhe jeni ftuar për intervistë.\n\nEkipi ynë do t\'ju kontaktojë së shpejti.\n\n'
                f'Me respekt,\nEkipi ValorEstate'
            ),
            [item.email],
        )
    elif status == 'rejected':
        NotificationService.send(
            'ValorEstate — Përgjigje për aplikimin tuaj',
            (
                f'Përshëndetje {item.first_name},\n\n'
                f'Faleminderit për interesin tuaj për pozicionin "{item.position}".\n'
                f'Pas shqyrtimit, nuk mund të vazhdojmë me hapat e mëtejshëm.\n\n'
                f'Ju urojmë suksese!\n\nMe respekt,\nEkipi ValorEstate'
            ),
            [item.email],
        )

    messages.success(request, f'Statusi i aplikimit të {item.full_name} u përditësua.')
    return redirect('superadmin:applications')


@superadmin_required
def valuations(request):
    items = PropertyValuation.objects.select_related('agency', 'agent')
    status = request.GET.get('status', '')
    if status in dict(PropertyValuation.STATUS_CHOICES):
        items = items.filter(status=status)

    return render(request, 'superadmin/site/valuations.html', {
        'section': 'site_valuations',
        'page_obj': _page(request, items),
        'total':    items.count(),
        'statuses': PropertyValuation.STATUS_CHOICES,
        'active_status': status,
    })


@superadmin_required
@require_POST
def valuation_status(request, pk):
    item = get_object_or_404(PropertyValuation, pk=pk)
    status = request.POST.get('status')
    if status in dict(PropertyValuation.STATUS_CHOICES):
        item.status = status
        item.save(update_fields=['status'])
        messages.success(request, 'Statusi u përditësua.')
    return redirect('superadmin:valuations')


@superadmin_required
def blog_categories(request):
    form = PostCategoryForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        category = form.save()
        messages.success(request, f'Kategoria "{category.name}" u krijua.')
        return redirect('superadmin:blog_categories')

    return render(request, 'superadmin/site/blog_categories.html', {
        'section': 'blog',
        'categories': PostCategory.objects.annotate(posts_total=Count('posts')),
        'form': form,
    })


@superadmin_required
@require_POST
def blog_category_delete(request, pk):
    category = get_object_or_404(PostCategory, pk=pk)
    category.delete()
    messages.success(request, 'Kategoria u fshi.')
    return redirect('superadmin:blog_categories')


@superadmin_required
def blog_posts(request):
    posts = Post.objects.select_related('category', 'author')
    status = request.GET.get('status', '')
    if status in dict(Post.STATUS_CHOICES):
        posts = posts.filter(status=status)

    return render(request, 'superadmin/site/blog_posts.html', {
        'section': 'blog',
        'page_obj': _page(request, posts),
        'total':    posts.count(),
        'statuses': Post.STATUS_CHOICES,
        'active_status': status,
    })


@superadmin_required
def blog_post_add(request):
    form = PostForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Artikulli u krijua me sukses!')
        return redirect('superadmin:blog_posts')

    return render(request, 'superadmin/site/blog_post_form.html', {
        'section': 'blog',
        'form': form, 'action': 'add', 'agents': Agent.objects.filter(is_active=True),
    })


@superadmin_required
def blog_post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Artikulli u përditësua me sukses!')
        return redirect('superadmin:blog_posts')

    return render(request, 'superadmin/site/blog_post_form.html', {
        'section': 'blog',
        'form': form, 'action': 'edit', 'post': post,
    })


@superadmin_required
@require_POST
def blog_post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    title = post.title
    post.delete()
    messages.success(request, f'Artikulli "{title}" u fshi.')
    return redirect('superadmin:blog_posts')
