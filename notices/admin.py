from django.contrib import admin
from .models import Notice, NoticeDistribution

# ============================================================
# 1. NOTICE DISTRIBUTION INLINE
# ============================================================
class NoticeDistributionInline(admin.TabularInline):
    model = NoticeDistribution
    extra = 1  # Notice ke sath aik khali target row by default nazar aaye gi


# ============================================================
# 2. NOTICE ADMIN
# ============================================================
@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Main table mein notice ki details
    list_display = (
        'title',          # Notice ka unwan
        'sender',         # Kis ne bheja (Admin / Teacher)
        'priority',       # High, Normal, Low priority
        'created_at'      # Kis waqt bheja gaya
    )
    
    # 2. LIST FILTER: Priority aur date ke hisaab se filter karna
    list_filter = (
        'priority', 
        'created_at'
    )
    
    # 3. SEARCH FIELDS: Title, message ya sender ki email se search
    search_fields = (
        'title', 
        'message', 
        'sender__email'
    )
    
    # 4. ORDERING: Sab se naye notices pehle nazar aayenge
    ordering = ('-created_at',)
    
    # Inline integration: Notice page ke andar hi target distribution select ho sake
    inlines = [NoticeDistributionInline]


# ============================================================
# 3. NOTICE DISTRIBUTION ADMIN (Standalone View)
# ============================================================
@admin.register(NoticeDistribution)
class NoticeDistributionAdmin(admin.ModelAdmin):
    
    list_display = (
        'notice',         # Kis notice ki baat ho rahi hai
        'target_type',    # Target category (e.g., CLASS, STUDENT, etc.)
        'target_id'       # Specific ID jo targeted hai
    )
    
    list_filter = (
        'target_type',
    )
    
    search_fields = (
        'notice__title', 
        'target_id'
    )