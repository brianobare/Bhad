from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
import logging
import os
from pathlib import Path

from .models import (
    NFTMint, NFTMetadata, NFTOwnership, Message, Notification,
    UserProfile, SolanaWallet
)
from django.db import models as django_models
import sys

# Import SolanaNFTMinter from parent directory
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
try:
    from Blockchain import SolanaNFTMinter
except ImportError:
    # Fallback if blockchain module not available
    SolanaNFTMinter = None

logger = logging.getLogger(__name__)

def home(request):
    """Home page: display featured NFTs and stats."""
    recent_mints = NFTMint.objects.filter(status='confirmed').order_by('-confirmed_at')[:6]
    total_mints = NFTMint.objects.filter(status='confirmed').count()
    total_creators = User.objects.filter(nft_mints__status='confirmed').distinct().count()
    
    context = {
        'recent_nfts': recent_mints,
        'total_mints': total_mints,
        'total_creators': total_creators,
    }
    return render(request, 'home.html', context)

def about(request):
    """About page."""
    return render(request, 'about.html')

def contact(request):
    """Contact page (basic)."""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        msg = request.POST.get('message')
        logger.info(f"Contact form: {name} ({email}) - {msg}")
        messages.success(request, 'Thank you! We received your message.')
        return redirect('contact')
    return render(request, 'contact.html')

def mint_view(request):
    """Handle NFT minting form."""
    if request.method == 'POST':
        return handle_mint_submission(request)
    
    # GET: show mint form
    context = {}
    return render(request, 'mint.html', context)

def handle_mint_submission(request):
    """Process mint form submission."""
    if not request.user.is_authenticated:
        messages.error(request, 'You must be logged in to mint NFTs.')
        return redirect('login')
    
    try:
        # Get form data
        name = request.POST.get('name')
        description = request.POST.get('description')
        content_type = request.POST.get('type')
        is_paid = request.POST.get('paid') == 'true'
        price = float(request.POST.get('price', 0)) if is_paid else 0
        treasury = request.POST.get('treasury', '')
        env = request.POST.get('env', 'devnet')
        
        # Get uploaded files
        asset_file = request.FILES.get('asset')
        keypair_file = request.FILES.get('keypair')
        
        if not asset_file or not keypair_file:
            messages.error(request, 'Asset and keypair files are required.')
            return redirect('mint')
        
        if not name or not description:
            messages.error(request, 'Name and description are required.')
            return redirect('mint')
        
        # Save uploaded files temporarily
        asset_path = save_temp_file(asset_file, 'asset')
        keypair_path = save_temp_file(keypair_file, 'keypair')
        
        # Initialize minter
        minter = SolanaNFTMinter(network=env)
        
        # Create metadata record
        metadata = NFTMetadata.objects.create(
            name=name,
            description=description,
            content_type=content_type,
            image_uri='',  # Will be updated after minting
        )
        
        # Create pending mint record
        nft_mint = NFTMint.objects.create(
            creator=request.user,
            metadata=metadata,
            status='pending',
            is_paid=is_paid,
            price_sol=price,
        )
        
        # Call Solana minter
        result = minter.mint_nft(
            asset_path=asset_path,
            name=name,
            description=description,
            content_type=content_type,
            creator_keypair_path=keypair_path,
            is_paid=is_paid,
            price_sol=price if is_paid else None,
            treasury_address=treasury if treasury else None,
        )
        
        # Update records based on result
        if result.get('success'):
            nft_mint.mint_address = result.get('mint_address', '')
            nft_mint.transaction_hash = result.get('transaction_hash', '')
            nft_mint.status = 'confirmed'
            nft_mint.save()
            
            metadata.image_uri = result.get('asset_uri', '')
            metadata.metadata_uri = result.get('metadata_uri', '')
            metadata.save()
            
            # Create ownership record
            NFTOwnership.objects.create(
                nft_mint=nft_mint,
                owner=request.user,
            )
            
            # Create notification
            Notification.objects.create(
                user=request.user,
                notification_type='mint_success',
                title='NFT Minted Successfully',
                message=f"Your NFT '{name}' has been minted!",
                related_nft=nft_mint,
            )
            
            messages.success(request, f"NFT '{name}' minted successfully!")
        else:
            nft_mint.status = 'failed'
            nft_mint.save()
            error_msg = result.get('error', 'Unknown error')
            
            Notification.objects.create(
                user=request.user,
                notification_type='mint_failed',
                title='NFT Mint Failed',
                message=f"Failed to mint '{name}': {error_msg}",
                related_nft=nft_mint,
            )
            
            messages.error(request, f"Mint failed: {error_msg}")
        
        # Clean up temp files
        cleanup_temp_file(asset_path)
        cleanup_temp_file(keypair_path)
        
        return redirect('home')
        
    except Exception as e:
        logger.error(f"Mint submission error: {str(e)}")
        messages.error(request, f"Error: {str(e)}")
        return redirect('mint')

def profile_view(request, username=None):
    """User profile page."""
    if username is None:
        # Get current user if logged in, otherwise show placeholder
        user = request.user if request.user.is_authenticated else None
    else:
        user = get_object_or_404(User, username=username)
    
    # If no user, show empty profile page
    if user is None:
        context = {'profile_user': None}
        return render(request, 'profile.html', context)
    
    profile, _ = UserProfile.objects.get_or_create(user=user)
    nfts = NFTMint.objects.filter(creator=user, status='confirmed').select_related('metadata')
    follower_count = profile.followers.count()
    following_count = user.profile.followers.count() if hasattr(user, 'profile') else 0
    
    context = {
        'profile_user': user,
        'profile': profile,
        'nfts': nfts,
        'follower_count': follower_count,
        'following_count': following_count,
        'nft_count': nfts.count(),
    }
    return render(request, 'profile.html', context)

def messages_view(request):
    """Direct messages page."""
    if not request.user.is_authenticated:
        # Return empty context for unauthenticated users
        return render(request, 'messages.html', {
            'conversation_users': [],
            'selected_user': None,
            'conversation': [],
            'unread_count': 0,
            'is_authenticated': False,
        })
    
    # Get conversations (unique users who sent/received messages)
    sent = Message.objects.filter(sender=request.user).values_list('recipient', flat=True).distinct()
    received = Message.objects.filter(recipient=request.user).values_list('sender', flat=True).distinct()
    conversation_users = User.objects.filter(id__in=set(list(sent) + list(received)))
    
    selected_user = None
    conversation = []
    
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient_id')
        content = request.POST.get('content')
        
        if recipient_id and content:
            recipient = get_object_or_404(User, id=recipient_id)
            msg = Message.objects.create(
                sender=request.user,
                recipient=recipient,
                content=content,
            )
            logger.info(f"Message from {request.user} to {recipient}")
    
    # Get selected conversation if provided
    selected_user_id = request.GET.get('user_id')
    if selected_user_id:
        selected_user = get_object_or_404(User, id=selected_user_id)
        conversation = Message.objects.filter(
            (django_models.Q(sender=request.user) & django_models.Q(recipient=selected_user)) |
            (django_models.Q(sender=selected_user) & django_models.Q(recipient=request.user))
        ).order_by('created_at')
        
        # Mark as read
        Message.objects.filter(sender=selected_user, recipient=request.user, read=False).update(read=True)
    
    context = {
        'conversation_users': conversation_users,
        'selected_user': selected_user,
        'conversation': conversation,
        'unread_count': Message.objects.filter(recipient=request.user, read=False).count(),
    }
    return render(request, 'messages.html', context)

def notifications_view(request):
    """Notifications page."""
    if not request.user.is_authenticated:
        # Return empty context for unauthenticated users
        return render(request, 'notifications.html', {
            'notifications': [],
            'unread_count': 0,
            'is_authenticated': False,
        })
    
    notifs = Notification.objects.filter(user=request.user).order_by('-created_at')
    unread_count = notifs.filter(read=False).count()
    
    # Mark all as read if requested
    if request.GET.get('mark_read'):
        notifs.update(read=True)
    
    context = {
        'notifications': notifs,
        'unread_count': unread_count,
    }
    return render(request, 'notifications.html', context)

def save_temp_file(uploaded_file, prefix):
    """Save uploaded file to temp directory."""
    temp_dir = Path('/tmp/bhad_uploads')
    temp_dir.mkdir(parents=True, exist_ok=True)
    file_path = temp_dir / f"{prefix}_{uploaded_file.name}"
    with open(file_path, 'wb') as f:
        for chunk in uploaded_file.chunks():
            f.write(chunk)
    return str(file_path)

def cleanup_temp_file(file_path):
    """Delete temp file."""
    try:
        Path(file_path).unlink()
    except Exception as e:
        logger.warning(f"Could not delete {file_path}: {e}")

