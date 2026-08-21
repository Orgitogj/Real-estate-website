from django.contrib import messages
from django.shortcuts import redirect, render

from ...forms import (
    ContactForm,
    JobApplicationForm,
    PropertyValuationForm,
    TestimonialForm,
)
from ...http import client_ip
from ...models import Agent, Testimonial
from ...ratelimit import public_form_rate_limit
from ...services import AgencyService, NotificationService, ValuationService


def about(request):
    return render(request, 'public/about.html', {
        'team': Agent.objects.filter(is_active=True, show_on_about=True).order_by('full_name')[:8],
        'stats': AgencyService.platform_stats(),
        'testimonials': (
            Testimonial.objects.filter(status=Testimonial.STATUS_APPROVED)
            .order_by('order', '-approved_at')[:4]
        ),
    })


def privacy_policy(request):
    return render(request, 'public/privacy_policy.html')


def terms_of_use(request):
    return render(request, 'public/terms_of_use.html')


@public_form_rate_limit('contact')
def contact(request):
    form = ContactForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        message = form.save(commit=False)
        message.ip_address = client_ip(request)
        message.save()

        NotificationService.notify_admin(
            f'[ValorEstate] Mesazh i ri nga {message.name}',
            (
                f'Emri: {message.name}\n'
                f'Email: {message.email}\n'
                f'Telefon: {message.phone or "—"}\n'
                f'Subjekti: {message.subject or "—"}\n\n'
                f'{message.message}'
            ),
        )
        NotificationService.send(
            'ValorEstate — Mesazhi juaj u pranua',
            (
                f'Përshëndetje {message.name},\n\n'
                f'Faleminderit që na kontaktuat. Ekipi ynë do t\'ju përgjigjet '
                f'brenda 24 orëve.\n\nMe respekt,\nEkipi ValorEstate'
            ),
            [message.email],
        )

        messages.success(request, 'Mesazhi juaj u dërgua me sukses!')
        return redirect('contact')

    return render(request, 'public/contact.html', {'form': form})


@public_form_rate_limit('careers')
def careers(request):
    form = JobApplicationForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        application = form.save(commit=False)
        application.ip_address = client_ip(request)
        application.save()

        NotificationService.notify_admin(
            f'[ValorEstate Karriera] Aplikim i ri — {application.position}',
            (
                f'Emri: {application.full_name}\n'
                f'Email: {application.email}\n'
                f'Telefon: {application.phone}\n'
                f'Pozicioni: {application.position}\n'
            ),
        )
        NotificationService.send(
            'ValorEstate — Aplikimi juaj u pranua',
            (
                f'Përshëndetje {application.first_name},\n\n'
                f'Faleminderit për interesin tuaj për pozicionin "{application.position}".\n'
                f'Ekipi ynë do t\'ju kontaktojë brenda 48 orëve.\n\n'
                f'Me respekt,\nEkipi ValorEstate'
            ),
            [application.email],
        )

        messages.success(request, 'Aplikimi juaj u dërgua me sukses!')
        return redirect('careers')

    return render(request, 'public/careers.html', {'form': form})


@public_form_rate_limit('valuation')
def valuation(request):
    form = PropertyValuationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        ValuationService.create(form, ip_address=client_ip(request))
        messages.success(request, 'Kërkesa juaj për vlerësim u dërgua me sukses!')
        return redirect('valuation')

    return render(request, 'public/valuation.html', {'form': form})


@public_form_rate_limit('testimonial')
def testimonial_submit(request):
    form = TestimonialForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        testimonial = form.save(commit=False)
        testimonial.status = Testimonial.STATUS_PENDING
        testimonial.ip_address = client_ip(request)
        testimonial.save()

        NotificationService.notify_admin(
            f'[ValorEstate] Testimonial i ri nga {testimonial.client_name}',
            (
                f'Emri: {testimonial.client_name}\n'
                f'Qyteti: {testimonial.client_city}\n'
                f'Agjenti: {testimonial.agent_display}\n'
                f'Vlerësimi: {"★" * testimonial.rating}\n\n'
                f'{testimonial.message}'
            ),
        )

        messages.success(request, 'Faleminderit! Përshtypja juaj do të publikohet pas miratimit.')
        return redirect('testimonial_submit')

    return render(request, 'public/testimonial_form.html', {
        'form': form,
        'testimonials': (
            Testimonial.objects.filter(status=Testimonial.STATUS_APPROVED)
            .order_by('order', '-approved_at')[:6]
        ),
    })
