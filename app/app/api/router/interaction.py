from django.urls import path
from app.api.viewsets.interaction import CreateInteraction, RecentInteractions, TopContacts, SpamReports

urlpatterns = [
    path('interaction/create', CreateInteraction.as_view()),
    path('interaction/recent', RecentInteractions.as_view()),
    path('interaction/top', TopContacts.as_view()),
    path('interaction/spam', SpamReports.as_view()),
]
