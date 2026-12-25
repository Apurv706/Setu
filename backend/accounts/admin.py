"""Admin screens for the Setu operations team.

The team uses these to find a family by phone or name, see a student's
details, and approve teachers, funders, reviewers and team members.
"""
from django.contrib import admin, messages
from django.utils import timezone

from .models import Account, Draft, RoleProfile, Student


class StudentInline(admin.TabularInline):
    model = Student
    extra = 0
    fields = ("name", "cls", "district", "school_name", "marks", "consent_at")
    readonly_fields = fields
    show_change_link = True
    can_delete = False


class ProfileInline(admin.TabularInline):
    model = RoleProfile
    extra = 0
    fields = ("role", "name", "status", "approved_at")
    readonly_fields = fields
    show_change_link = True
    can_delete = False


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("phone", "student_count", "roles", "created_at", "last_login_at")
    search_fields = ("phone", "students__name", "students__parent_name", "profiles__name")
    readonly_fields = ("phone", "created_at", "last_login_at")
    inlines = [StudentInline, ProfileInline]
    date_hierarchy = "created_at"

    @admin.display(description="students")
    def student_count(self, obj):
        return obj.students.count()

    @admin.display(description="staff profiles")
    def roles(self, obj):
        return ", ".join(p.get_role_display() for p in obj.profiles.all()) or "–"


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("name", "cls", "gender", "district", "state", "school_name", "marks", "parent_name", "phone", "consent_at")
    list_filter = ("state", "cls", "gender", "district")
    search_fields = ("name", "parent_name", "account__phone", "school_name", "udise", "district")
    readonly_fields = ("account", "client_id", "consent_at", "consent_method", "created_at", "updated_at", "client", "client_school")
    fieldsets = (
        (None, {"fields": ("account", "name", "cls", "gender", "parent_name")}),
        ("School", {"fields": ("state", "district", "school_name", "udise", "school_ref")}),
        ("Eligibility", {"fields": ("marks", "income", "marksheet")}),
        ("Consent", {"fields": ("consent_at", "consent_method")}),
        ("Technical", {"classes": ("collapse",), "fields": ("client_id", "client", "client_school", "created_at", "updated_at")}),
    )

    @admin.display(description="mobile", ordering="account__phone")
    def phone(self, obj):
        return obj.account.phone


@admin.register(RoleProfile)
class RoleProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "status", "phone", "detail", "created_at", "approved_at")
    list_filter = ("status", "role")
    search_fields = ("name", "account__phone")
    readonly_fields = ("account", "role", "data", "approved_by", "approved_at", "created_at", "updated_at")
    fields = ("account", "role", "name", "status", "data", "approved_by", "approved_at", "created_at", "updated_at")
    actions = ["approve", "reject"]

    @admin.display(description="mobile", ordering="account__phone")
    def phone(self, obj):
        return obj.account.phone

    @admin.display(description="details")
    def detail(self, obj):
        d = obj.data or {}
        bits = [d.get("schoolName"), d.get("district"), d.get("city"), d.get("ftype")]
        return " · ".join(str(b) for b in bits if b) or "–"

    @admin.action(description="Approve selected profiles")
    def approve(self, request, queryset):
        n = queryset.exclude(status="active").update(status="active", approved_by=request.user, approved_at=timezone.now())
        self.message_user(request, f"Approved {n} profile(s).", messages.SUCCESS)

    @admin.action(description="Mark selected profiles as not approved")
    def reject(self, request, queryset):
        n = queryset.update(status="rejected", approved_by=request.user, approved_at=timezone.now())
        self.message_user(request, f"Marked {n} profile(s) as not approved.", messages.WARNING)

    def save_model(self, request, obj, form, change):
        if "status" in form.changed_data and obj.status in ("active", "rejected"):
            obj.approved_by, obj.approved_at = request.user, timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(Draft)
class DraftAdmin(admin.ModelAdmin):
    list_display = ("account", "key", "step", "updated_at")
    list_filter = ("key",)
    search_fields = ("account__phone",)
    readonly_fields = ("account", "key", "step", "data", "updated_at")
