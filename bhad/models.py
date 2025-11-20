from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
import uuid

class SolanaWallet(models.Model):
    """Store user's Solana wallet info."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='solana_wallet')
    public_key = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100, blank=True)
    balance_sol = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.public_key[:8]}"

class NFTMetadata(models.Model):
    """Store NFT metadata (name, description, image URI)."""
    CONTENT_TYPES = [
        ('photo', 'Photo'),
        ('music', 'Music'),
    ]
    
    id_uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES)
    image_uri = models.URLField(help_text="IPFS or Arweave URI")
    metadata_uri = models.URLField(blank=True, help_text="Full metadata JSON URI")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.content_type})"

class NFTMint(models.Model):
    """Track each NFT mint transaction on Solana."""
    MINT_STATUS = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('failed', 'Failed'),
    ]
    
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nft_mints')
    metadata = models.ForeignKey(NFTMetadata, on_delete=models.CASCADE, related_name='mints')
    mint_address = models.CharField(max_length=50, unique=True, blank=True, help_text="Solana NFT mint address")
    transaction_hash = models.CharField(max_length=100, blank=True, help_text="Solana transaction signature")
    status = models.CharField(max_length=20, choices=MINT_STATUS, default='pending')
    is_paid = models.BooleanField(default=False)
    price_sol = models.DecimalField(max_digits=10, decimal_places=4, default=0, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.metadata.name} - {self.status}"

class NFTOwnership(models.Model):
    """Track NFT ownership (who owns the NFT, current price if listed)."""
    nft_mint = models.OneToOneField(NFTMint, on_delete=models.CASCADE, related_name='ownership')
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_listed = models.BooleanField(default=False)
    listing_price_sol = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nft_mint.metadata.name} owned by {self.owner.username if self.owner else 'unknown'}"

class Message(models.Model):
    """Direct messages between users."""
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Message from {self.sender.username} to {self.recipient.username}"

class Notification(models.Model):
    """Notifications for users (mints, messages, sales, follows)."""
    NOTIFICATION_TYPES = [
        ('mint_success', 'NFT Minted'),
        ('mint_failed', 'Mint Failed'),
        ('message', 'New Message'),
        ('sale', 'NFT Sold'),
        ('follow', 'New Follower'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    read = models.BooleanField(default=False)
    related_nft = models.ForeignKey(NFTMint, on_delete=models.SET_NULL, null=True, blank=True)
    related_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications_about_user')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.notification_type} for {self.user.username}"

class UserProfile(models.Model):
    """Extended user profile for creators."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    avatar_uri = models.URLField(blank=True)
    followers = models.ManyToManyField(User, symmetrical=False, related_name='following')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile of {self.user.username}"


