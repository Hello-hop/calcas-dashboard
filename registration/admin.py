from django.contrib import admin

from registration.models import (
    LegalRepresentative,
    Pupil,
    RegistrationSupervisor,
    RegistrationCampaign,
    RegistrationFile,
    PupilLegalRepresentative,
)


@admin.register(LegalRepresentative)
class LegalRepresentativeAdmin(admin.ModelAdmin):
    list_display = ("user", "lastname", "firstname", "phone_mobile", "date_creation")
    search_fields = ("firstname", "lastname", "user__username")
    list_filter = ("date_creation",)


@admin.register(Pupil)
class PupilAdmin(admin.ModelAdmin):
    list_display = ("lastname", "firstname", "birth_date", "grade")
    search_fields = ("firstname", "lastname")
    list_filter = ("grade",)


@admin.register(RegistrationSupervisor)
class RegistrationSupervisorAdmin(admin.ModelAdmin):
    list_display = ("user", "lastname", "firstname")
    search_fields = ("firstname", "lastname", "user__username")


@admin.register(RegistrationCampaign)
class RegistrationCampaignAdmin(admin.ModelAdmin):
    list_display = ("year",)
    ordering = ("-year",)


@admin.register(RegistrationFile)
class RegistrationFileAdmin(admin.ModelAdmin):
    list_display = ("pupil", "campaign", "is_closed", "charter_accepted")
    search_fields = ("pupil__firstname", "pupil__lastname")
    list_filter = ("is_closed", "charter_accepted", "campaign")
    raw_id_fields = ("pupil", "campaign")


@admin.register(PupilLegalRepresentative)
class PupilLegalRepresentativeAdmin(admin.ModelAdmin):
    list_display = ("pupil", "legal_representative")
    search_fields = ("pupil__firstname", "pupil__lastname", "legal_representative__firstname", "legal_representative__lastname")
    raw_id_fields = ("pupil", "legal_representative")
