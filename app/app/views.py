from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from app.models.user import User
from app.models.interaction import Interaction
from django.db.models import Count
from app.models.contact import Contact
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages


def signup_view(request):
    if request.method == 'POST':
        User.objects.create_user(
            phone_number=request.POST['phone_number'],
            password=request.POST['password'],
            first_name=request.POST['first_name'],
            last_name=request.POST.get('last_name', ''),
            email=request.POST.get('email', '')
        )
        return redirect('login')
    return render(request, 'signup.html')

def login_view(request):
    if request.method == 'POST':
        phone_number = request.POST['phone_number']
        password = request.POST['password']
        user = authenticate(request, username=phone_number, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
    return render(request, 'login.html')

@login_required
def dashboard_view(request):
    user = request.user
    q = request.GET.get('q', None)
    search_results = []
    if q:
        search_results = User.objects.filter(first_name__icontains=q) | User.objects.filter(phone_number__icontains=q)

    interactions = Interaction.objects.filter(initiator=user)[:5]
    top_contacts = Interaction.objects.filter(initiator=user).values('receiver__first_name', 'receiver__last_name').annotate(count=Count('id')).order_by('-count')[:5]
    spam_reports = Interaction.objects.filter(interaction_type='SPAM_REPORT').values('receiver__phone_number').annotate(spam_count=Count('id'))

    return render(request, 'dashboard.html', {
        'user': user,
        'interactions': interactions,
        'top_contacts': top_contacts,
        'spam_reports': spam_reports,
        'search_results': search_results
    })

@csrf_exempt
@login_required
def report_spam(request):
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        receiver = User.objects.get(id=receiver_id)
        Interaction.objects.create(initiator=request.user, receiver=receiver, interaction_type='SPAM_REPORT')
        return redirect('dashboard')
    return redirect('dashboard')

def logout_view(request):
    logout(request)
    return redirect('login')

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from datetime import datetime
from app.models.interaction import Interaction   # adjust import if your model is elsewhere
from app.models.user import User
from django.core.paginator import Paginator

@login_required
def dashboard_view(request):
    user = request.user

    # GET params
    q = request.GET.get('q', '').strip()
    type_filter = request.GET.get('type', '').strip()   # expected e.g. "CALL" or "call" or "Message"
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 10))

    # Normalize type filter to uppercase constant values used in model
    type_filter_norm = None
    if type_filter:
        t = type_filter.strip().upper()
        if t in ('CALL', 'MESSAGE', 'SPAM_REPORT', 'SPAM', 'SPAMREPORT'):
            # map known synonyms
            if t == 'SPAM':
                type_filter_norm = 'SPAM_REPORT'
            elif t == 'SPAMREPORT':
                type_filter_norm = 'SPAM_REPORT'
            else:
                type_filter_norm = t

    # Recent interactions for this user (either initiated or received)
    interactions_qs = Interaction.objects.filter(
        Q(initiator=user) | Q(receiver=user)
    )

    if type_filter_norm:
        interactions_qs = interactions_qs.filter(interaction_type=type_filter_norm)

    # If search query is provided, use it to filter related users/contacts names/phones
    # If your search is supposed to search Contacts (separate model), you can extend here.
    if q:
        # search in initiator or receiver names or phone numbers
        interactions_qs = interactions_qs.filter(
            Q(initiator__first_name__icontains=q) |
            Q(initiator__last_name__icontains=q) |
            Q(initiator__phone_number__icontains=q) |
            Q(receiver__first_name__icontains=q) |
            Q(receiver__last_name__icontains=q) |
            Q(receiver__phone_number__icontains=q)
        )

    # Pagination
    paginator = Paginator(interactions_qs.order_by('-timestamp'), page_size)
    interactions_page = paginator.get_page(page)

    # Top contacts: people this user contacts most (count interactions where initiator=user grouped by receiver)
    top_contacts_qs = Interaction.objects.filter(initiator=user).values(
        'receiver', 'receiver__first_name', 'receiver__last_name', 'receiver__phone_number'
    ).annotate(interaction_count=Count('id')).order_by('-interaction_count')[:10]

    # Spam reports aggregation for receivers (count of interactions of type SPAM_REPORT)
    spam_qs = Interaction.objects.filter(interaction_type='SPAM_REPORT')

    # Support date range filter for spam
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date)
            spam_qs = spam_qs.filter(timestamp__gte=sd)
        except ValueError:
            pass
    if end_date:
        try:
            ed = datetime.fromisoformat(end_date)
            spam_qs = spam_qs.filter(timestamp__lte=ed)
        except ValueError:
            pass

    spam_reports = spam_qs.values('receiver__phone_number').annotate(spam_count=Count('id')).order_by('-spam_count')

    # Search results (if q provided we can also run the standard user/contact search)
    search_results = []
    if q:
        # try user matches
        user_matches = User.objects.filter(
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(phone_number__icontains=q)
        ).distinct()
        # prepare list of dicts for display
        search_results = [{
            'id': u.id,
            'receiver_full_name': f"{u.first_name} {u.last_name}".strip(),
            'phone_number': u.phone_number
        } for u in user_matches]

    context = {
        'user': user,
        'interactions': interactions_page,       # .object_list available in template
        'top_contacts': top_contacts_qs,
        'spam_reports': spam_reports,
        'search_results': search_results,
        # Keep GET params to re-populate form fields
        'request': request,
    }

    return render(request, 'dashboard.html', context)

@login_required
def add_interaction(request):
    if request.method == "POST":
        receiver_phone = request.POST.get("receiver_phone")
        interaction_type = request.POST.get("interaction_type")

        try:
            receiver = User.objects.get(phone_number=receiver_phone)
            Interaction.objects.create(
                initiator=request.user,
                receiver=receiver,
                interaction_type=interaction_type
            )
            messages.success(request, "Interaction added successfully!")
        except User.DoesNotExist:
            messages.error(request, "No user found with that phone number.")
        return redirect("dashboard")
