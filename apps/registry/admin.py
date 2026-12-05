from django.contrib import admin

from . import models as m

for model in (m.Unit, m.Researcher, m.Project, m.Research, m.Funding, m.PartnerInstitution, m.Collaboration):
    admin.site.register(model)
