from django.contrib import admin
from .models import Medicine

# Register the Medicine model so it shows up in the admin panel
admin.site.register(Medicine)
