from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from ...http import safe_referer
from ...models import Property
from ...permissions import customer_required
from ...services import FavoriteService, SearchService


@customer_required
def favorite_list(request):
    queryset = FavoriteService.list_for(request.user)
    page = SearchService.paginate(queryset, request.GET.get('page'), page_size=9)

    return render(request, 'account/favorites.html', {
        'section': 'favorites',
        'page_obj':     page,
        'properties':   page.object_list,
        'total':        queryset.count(),
        'favorite_ids': FavoriteService.ids_for(request.user),
    })


@require_POST
def favorite_toggle(request, pk):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if not request.user.is_authenticated:
        if is_ajax:
            return JsonResponse(
                {'ok': False, 'authenticated': False, 'message': 'Hyni për të ruajtur pronën.'},
                status=401,
            )
        target = safe_referer(request, '/')
        login_url = reverse('account:login')
        return redirect(f'{login_url}?{urlencode({"next": target})}')

    prop = get_object_or_404(Property, pk=pk)
    added = FavoriteService.toggle(request.user, prop)

    if is_ajax:
        return JsonResponse({
            'ok': True,
            'authenticated': True,
            'favorited': added,
            'count': FavoriteService.count_for(request.user),
        })

    messages.success(
        request,
        'Prona u ruajt te të preferuarat.' if added else 'Prona u hoq nga të preferuarat.',
    )
    return redirect(safe_referer(request, reverse('account:favorites')))


@customer_required
@require_POST
def favorite_remove(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    FavoriteService.remove(request.user, prop)
    messages.success(request, 'Prona u hoq nga të preferuarat.')
    return redirect('account:favorites')
