from django.contrib import admin

# Register new NFT-related models
from .models import (
    SolanaWallet,
    NFTMetadata,
    NFTMint,
    NFTOwnership,
    Message,
    Notification,
    UserProfile,
)


@admin.register(SolanaWallet)
class SolanaWalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'public_key', 'balance_sol', 'created_at')


@admin.register(NFTMetadata)
class NFTMetadataAdmin(admin.ModelAdmin):
    list_display = ('name', 'content_type', 'created_at')
    search_fields = ('name',)


@admin.register(NFTMint)
class NFTMintAdmin(admin.ModelAdmin):
    list_display = ('metadata', 'creator', 'status', 'mint_address', 'created_at')
    list_filter = ('status', 'is_paid')


@admin.register(NFTOwnership)
class NFTOwnershipAdmin(admin.ModelAdmin):
    list_display = ('nft_mint', 'owner', 'is_listed', 'listing_price_sol')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'created_at', 'read')
    search_fields = ('sender__username', 'recipient__username', 'content')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'created_at', 'read')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at')
