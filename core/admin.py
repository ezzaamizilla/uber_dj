from django.contrib import admin
from .models import User, ServiceRequest, Payment, Review

admin.site.register(User)
admin.site.register(ServiceRequest)
admin.site.register(Payment)
admin.site.register(Review)