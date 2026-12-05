from django.contrib import admin

from .models import Dataset, ResearchAsset, ResearchOutput

admin.site.register(ResearchAsset)
admin.site.register(Dataset)
admin.site.register(ResearchOutput)
