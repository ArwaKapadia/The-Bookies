from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.contrib.auth.models import User
from store.models import Product, Category, Order, Cart, Profile
from django.utils import timezone
from datetime import timedelta
import json
import re

# Create your views here.

@csrf_exempt
@require_http_methods(["POST"])
def chatbot_response(request):
    """
    Chatbot endpoint that processes user messages and returns responses
    """
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        user_id = data.get('user_id')  # We'll need to pass this from frontend
        
        if not user_message:
            return JsonResponse({
                'success': False,
                'message': 'Please provide a message'
            })
        
        # Process the message and generate response
        response = generate_chatbot_response(user_message, user_id)
        
        return JsonResponse({
            'success': True,
            'response': response
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })


def generate_chatbot_response(user_message, user_id=None):
    """
    Generate chatbot response based on user input
    """
    user_message_lower = user_message.lower()
    
    # Greetings - check first
    if any(word in user_message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']):
        return "👋 Hello! I'm your personal bookstore assistant. I can help you with:\n\n📚 **Books:** Check availability, get descriptions, find prices\n🛒 **Shopping:** View cart, track orders, delivery info\n👤 **Account:** Profile details, password changes, updates\n\nWhat would you like help with today?"
    
    # Help requests
    if any(word in user_message_lower for word in ['help', 'what can you do', 'capabilities', 'features']):
        return "🤖 **I'm your Bookstore AI Assistant!**\n\nHere's what I can help you with:\n\n📚 **Book Information:**\n• Check if books are available\n• Get detailed descriptions\n• Find pricing information\n• Search for specific titles\n\n🛒 **Shopping Experience:**\n• View items in your cart\n• Check order status\n• Track delivery times\n• View purchase history\n\n👤 **Account Management:**\n• View profile details\n• Help with password changes\n• Update personal information\n• Modify account settings\n\n💡 **Try asking me:**\n• 'Is Harry Potter available?'\n• 'What is The Great Gatsby about?'\n• 'How much is Pride and Prejudice?'\n• 'Show me my cart'\n• 'Help me with my account'\n• 'When will my order arrive?'\n\nWhat would you like to know?"
    
    # Book availability and details - check early
    if any(word in user_message_lower for word in ['available', 'in stock', 'have', 'stock', 'book', 'books', 'search', 'find', 'looking for', 'is this book available']):
        # Extract book query from message
        book_query = extract_book_query(user_message)
        if book_query:
            # Search for specific books
            search_results = search_for_books(book_query)
            return search_results
        else:
            return "I can help you check book availability! Please let me know the specific book title you're looking for, or browse our collection. For example: 'Is Harry Potter available?' or 'Do you have The Great Gatsby?'"
    
    # Book details and descriptions
    if any(word in user_message_lower for word in ['about', 'description', 'what is', 'tell me about', 'details', 'what is this book about']):
        book_query = extract_book_query(user_message)
        if book_query:
            book_details = get_book_details(book_query)
            return book_details
        else:
            return "Please specify which book you'd like to know more about. For example: 'What is Harry Potter about?' or 'Tell me about The Great Gatsby'"
    
    # Book pricing
    if any(word in user_message_lower for word in ['price', 'cost', 'how much', 'costs', 'pricing', 'price of any book']):
        book_query = extract_book_query(user_message)
        if book_query:
            price_info = get_book_price(book_query)
            return price_info
        else:
            return "Please specify which book's price you'd like to know. For example: 'How much is Harry Potter?' or 'What's the price of The Great Gatsby?'"
    
    # Cart management
    if any(word in user_message_lower for word in ['cart', 'basket', 'items', 'what i have', 'my items', 'shopping cart', 'items in my cart']):
        if user_id:
            cart_info = get_cart_items(user_id)
            return cart_info
        else:
            return "I can help you view your cart! Please log in to see your cart items. Once logged in, I can show you exactly what books you have in your cart."
    
    # Account management
    if any(word in user_message_lower for word in ['account', 'profile', 'my account', 'account details', 'personal info', 'help me with my account']):
        if user_id:
            account_info = get_account_info(user_id)
            return account_info
        else:
            return "I can help you manage your account! Please log in to access your account information. Once logged in, I can show you your profile details and help you make changes."
    
    # Account changes
    if any(word in user_message_lower for word in ['change', 'update', 'modify', 'edit', 'birthdate', 'birthday', 'password', 'email', 'phone']):
        if user_id:
            change_help = get_account_change_help(user_message_lower)
            return change_help
        else:
            return "I can help you make changes to your account! Please log in first."
    
    # Order tracking and purchase history
    if any(word in user_message_lower for word in ['order', 'purchase', 'bought', 'delivery', 'shipping', 'when', 'arrive', 'track', 'history', 'items i purchased', 'how long', 'reach']):
        if user_id:
            order_info = get_order_info(user_id, user_message_lower)
            return order_info
        else:
            return "I can help you track your orders and delivery! Please log in to see your purchase history and get delivery estimates for your purchased books."
    
    # Book categories - check after book-specific queries
    if any(word in user_message_lower for word in ['category', 'categories', 'genre', 'type']):
        categories = get_book_categories()
        if categories:
            return f"We offer these book categories: {', '.join(categories)}. Browse by category to discover new books!"
        return "We offer various book categories including Fiction, Non-Fiction, Science Fiction, Romance, Mystery, and more. Browse by category to discover new books!"
    
    # Payment questions
    if any(word in user_message_lower for word in ['payment', 'pay', 'credit card', 'paypal', 'cash']):
        return "We accept credit cards, PayPal, and other secure payment methods."
    
    # Return/refund questions
    if any(word in user_message_lower for word in ['return', 'refund', 'exchange', 'wrong book']):
        return "We have a 30-day return policy. Contact our customer support team to initiate returns."
    
    # General bookstore questions
    if any(word in user_message_lower for word in ['bookstore', 'store', 'location', 'address', 'hours']):
        return "We're an online bookstore available 24/7. No physical locations."
    
    # Contact/support
    if any(word in user_message_lower for word in ['contact', 'support', 'help', 'customer service', 'phone', 'email']):
        return "Contact our customer support team for immediate assistance."
    
    # Thank you
    if any(word in user_message_lower for word in ['thank', 'thanks', 'appreciate']):
        return "You're welcome! Need anything else?"
    
    # Default response for unrecognized queries
    return "I can help you with:\n\n📚 **Book Information:**\n• Check book availability\n• Get book descriptions\n• Find book prices\n• Search for specific books\n\n🛒 **Shopping:**\n• View your cart items\n• Check order status\n• Track delivery\n\n👤 **Account Management:**\n• View account details\n• Update profile information\n• Change password\n• Modify personal details\n\n💡 **Examples:**\n• 'Is Harry Potter available?'\n• 'What is The Great Gatsby about?'\n• 'How much is Pride and Prejudice?'\n• 'Show me my cart'\n• 'Help me with my account'\n• 'When will my order arrive?'\n\nWhat would you like to know?"


def search_for_books(query):
    """
    Search for books in the database based on user query
    """
    try:
        # First try exact or partial title match
        books = Product.objects.filter(
            Q(title__icontains=query) | 
            Q(author__icontains=query) |
            Q(description__icontains=query)
        )
        
        if not books.exists():
            # If no results, try partial word matching
            words = query.split()
            for word in words:
                if len(word) > 2:  # Only search for words longer than 2 characters
                    books = Product.objects.filter(
                        Q(title__icontains=word) | 
                        Q(author__icontains=word)
                    )
                    if books.exists():
                        break
        
        if books.exists():
            if books.count() == 1:
                book = books.first()
                availability = "✅ Available for Download" if book.digital_file else "❌ Currently Unavailable"
                product_type = book.get_product_type_display()
                return f"✅ **Book Found!**\n\n📚 **{book.title}**\n👤 Author: {book.author or 'Unknown Author'}\n💰 Price: ${book.price}\n📱 Type: {product_type}\n✅ Availability: {availability}\n🏷️ Category: {book.category.name if book.category else 'Uncategorized'}\n\nWould you like to know more about this book or add it to your cart?"
            else:
                book_list = []
                for i, book in enumerate(books[:5], 1):  # Limit to 5 results
                    availability = "✅ Available" if book.digital_file else "❌ Unavailable"
                    book_list.append(f"{i}. **{book.title}** by {book.author or 'Unknown Author'} - ${book.price} - {availability}")
                
                return f"📚 **Found {books.count()} books:**\n\n" + "\n".join(book_list) + "\n\nWould you like more details about any specific book? Just ask me about the book title or author!"
        else:
            return f"❌ Sorry, I couldn't find any books matching '{query}'. Try searching with different keywords or browse our categories."
            
    except Exception as e:
        return f"Sorry, there was an error searching for books. Please try again."


def get_book_details(query):
    """
    Get detailed information about a specific book
    """
    try:
        books = Product.objects.filter(
            Q(title__icontains=query) | 
            Q(author__icontains=query)
        )
        
        if books.exists():
            if books.count() == 1:
                book = books.first()
                availability = "✅ Available for Download" if book.digital_file else "❌ Currently Unavailable"
                product_type = book.get_product_type_display()
                
                # Truncate description if too long
                description = book.description
                if len(description) > 300:
                    description = description[:300] + "..."
                
                details = f"📚 **{book.title}**\n\n"
                details += f"👤 **Author:** {book.author or 'Unknown Author'}\n"
                details += f"💰 **Price:** ${book.price}\n"
                details += f"📱 **Type:** {product_type}\n"
                details += f"✅ **Availability:** {availability}\n"
                details += f"🏷️ **Category:** {book.category.name if book.category else 'Uncategorized'}\n"
                details += f"📅 **Added:** {book.created_at.strftime('%B %Y')}\n\n"
                details += f"📖 **Description:**\n{description}\n\n"
                
                if book.tags:
                    details += f"🏷️ **Tags:** {book.tags}\n\n"
                
                details += "Would you like to add this book to your cart or know more about pricing?"
                
                return details
            else:
                return f"I found {books.count()} books with similar names. Please be more specific about which book you want details for. You can ask me about the exact title or author."
        else:
            return f"❌ Sorry, I couldn't find any books matching '{query}'. Please check the spelling or try a different search term."
            
    except Exception as e:
        return f"Sorry, there was an error getting book details. Please try again."


def get_book_price(query):
    """
    Get pricing information for a specific book
    """
    try:
        books = Product.objects.filter(
            Q(title__icontains=query) | 
            Q(author__icontains=query)
        )
        
        if books.exists():
            if books.count() == 1:
                book = books.first()
                availability = "✅ Available for Download" if book.digital_file else "❌ Currently Unavailable"
                product_type = book.get_product_type_display()
                
                price_info = f"💰 **{book.title}**\n\n"
                price_info += f"👤 **Author:** {book.author or 'Unknown Author'}\n"
                price_info += f"💵 **Price:** ${book.price}\n"
                price_info += f"📱 **Type:** {product_type}\n"
                price_info += f"✅ **Availability:** {availability}\n"
                
                if book.category:
                    price_info += f"🏷️ **Category:** {book.category.name}\n"
                
                if book.price == 0:
                    price_info += "\n🎉 **This book is FREE!**\n"
                elif book.price < 10:
                    price_info += "\n💡 **Great value!** This book is priced under $10.\n"
                elif book.price < 25:
                    price_info += "\n💡 **Good price!** This book is reasonably priced.\n"
                
                price_info += "\nWould you like to add this book to your cart or know more details?"
                
                return price_info
            else:
                return f"I found {books.count()} books with similar names. Please be more specific about which book's price you want to know. You can ask me about the exact title or author."
        else:
            return f"❌ Sorry, I couldn't find any books matching '{query}'. Please check the spelling or try a different search term."
            
    except Exception as e:
        return f"Sorry, there was an error getting book pricing. Please try again."


def get_cart_items(user_id):
    """
    Get items in user's cart
    """
    try:
        cart_items = Cart.objects.filter(user_id=user_id)
        
        if not cart_items.exists():
            return "🛒 **Your Cart**\n\nYour cart is empty. Start shopping to add some great books!"
        
        cart_list = []
        total_price = 0
        
        for item in cart_items:
            book = item.product
            item_total = book.price * item.quantity
            total_price += item_total
            cart_list.append(f"• **{book.title}** by {book.author or 'Unknown Author'}\n  Quantity: {item.quantity} | Price: ${book.price} | Total: ${item_total}")
        
        return f"🛒 **Your Cart**\n\n" + "\n\n".join(cart_list) + f"\n\n💰 **Total: ${total_price}**\n\nYou have {cart_items.count()} item(s) in your cart. Ready to checkout?"
        
    except Exception as e:
        return "Sorry, there was an error accessing your cart. Please try refreshing the page."


def get_account_info(user_id):
    """
    Get user account information
    """
    try:
        user = User.objects.get(id=user_id)
        profile = Profile.objects.get(user=user)
        
        account_info = f"👤 **Your Account**\n\n"
        account_info += f"Name: {user.get_full_name() or user.username}\n"
        account_info += f"Email: {user.email}\n"
        account_info += f"Username: {user.username}\n"
        account_info += f"Member since: {user.date_joined.strftime('%B %Y')}\n"
        
        if profile.birthdate:
            account_info += f"Birth Date: {profile.birthdate.strftime('%B %d, %Y')}\n"
        if profile.phone_number:
            account_info += f"Phone: {profile.phone_number}\n"
        if profile.address:
            account_info += f"Address: {profile.address}\n"
        
        account_info += f"\nI can help you update your profile information, change password, or manage your preferences."
        
        return account_info
        
    except User.DoesNotExist:
        return "❌ User not found. Please log in again."
    except Profile.DoesNotExist:
        return "❌ Profile not found. Please contact support."
    except Exception as e:
        return "Sorry, there was an error accessing your account information. Please try again."


def get_account_change_help(message):
    """
    Provide help for account changes
    """
    if any(word in message for word in ['password', 'pass']):
        return "🔐 **Change Password**\n\nTo change your password:\n1. Go to your account settings\n2. Click 'Change Password'\n3. Enter your current password\n4. Enter your new password (min 8 characters)\n5. Confirm the new password\n\n💡 **Password Tips:**\n• Use a mix of letters, numbers, and symbols\n• Avoid common words or personal info\n• Make it at least 8 characters long\n\n🔒 **Security:** Your password is encrypted and never stored in plain text."
    
    elif any(word in message for word in ['birthdate', 'birthday', 'birth']):
        return "🎂 **Update Birth Date**\n\nTo update your birth date:\n1. Go to your account profile\n2. Click 'Edit Profile'\n3. Update your birth date\n4. Click 'Save Changes'\n\n💡 **Why Update Birth Date?**\n• Personalized book recommendations\n• Age-appropriate content filtering\n• Birthday special offers\n• Better customer experience\n\n📅 **Format:** Use MM/DD/YYYY format"
    
    elif any(word in message for word in ['email', 'mail']):
        return "📧 **Update Email**\n\nTo update your email:\n1. Go to your account settings\n2. Click 'Change Email'\n3. Enter your new email address\n4. Verify the new email\n5. Confirm the change\n\n💡 **Important:**\n• You'll receive a verification email\n• Old email will be deactivated\n• All notifications will go to new email\n• Order confirmations and updates\n\n⚠️ **Note:** Keep your email updated for important account notifications!"
    
    elif any(word in message for word in ['phone', 'number']):
        return "📱 **Update Phone Number**\n\nTo update your phone number:\n1. Go to your account profile\n2. Click 'Edit Profile'\n3. Update your phone number\n4. Click 'Save Changes'\n\n💡 **Benefits:**\n• SMS notifications for orders\n• Delivery updates\n• Security alerts\n• Two-factor authentication\n\n📱 **Format:** Use standard phone format (e.g., +1-555-123-4567)"
    
    elif any(word in message for word in ['address', 'location']):
        return "🏠 **Update Address**\n\nTo update your address:\n1. Go to your account profile\n2. Click 'Edit Profile'\n3. Update your address\n4. Click 'Save Changes'\n\n💡 **Why Update Address?**\n• Accurate billing information\n• Tax calculations\n• Regional content availability\n• Localized recommendations\n\n🌍 **Note:** Address changes may affect pricing and availability."
    
    elif any(word in message for word in ['profile', 'picture', 'avatar']):
        return "🖼️ **Update Profile Picture**\n\nTo update your profile picture:\n1. Go to your account profile\n2. Click 'Edit Profile'\n3. Upload new profile picture\n4. Click 'Save Changes'\n\n💡 **Picture Requirements:**\n• JPG, PNG, or GIF format\n• Maximum size: 5MB\n• Recommended: 200x200 pixels\n• Square aspect ratio works best\n\n🎨 **Personalization:** A profile picture makes your account more personal!"
    
    else:
        return "🔄 **Account Changes**\n\nI can help you with:\n\n🔐 **Security:**\n• Changing password\n• Two-factor authentication\n\n👤 **Profile:**\n• Updating birth date\n• Changing profile picture\n• Modifying personal info\n\n📧 **Communication:**\n• Changing email address\n• Updating phone number\n• Notification preferences\n\n🏠 **Location:**\n• Updating address\n• Regional preferences\n\nWhat specific change would you like to make? I can provide step-by-step instructions!"


def get_order_info(user_id, message):
    """
    Get order information and delivery tracking
    """
    try:
        # Get user's orders
        orders = Order.objects.filter(user_id=user_id).order_by('-created_at')
        
        if not orders.exists():
            return "📦 **Your Orders**\n\nYou haven't placed any orders yet. Start shopping to see your order history here!"
        
        # Check if asking about specific order or general delivery
        if any(word in message for word in ['delivery', 'shipping', 'when', 'arrive', 'track', 'reach']):
            # Get latest order for delivery info
            latest_order = orders.first()
            
            # Calculate delivery estimate based on order status
            if latest_order.status == 'PAID':
                delivery_date = latest_order.created_at + timedelta(days=2)  # 2 business days for digital
                status_text = "✅ Order Confirmed - Processing"
            elif latest_order.status == 'PENDING':
                delivery_date = latest_order.created_at + timedelta(days=5)  # 5 business days if pending
                status_text = "⏳ Payment Pending"
            else:
                delivery_date = latest_order.created_at + timedelta(days=1)  # 1 day for failed orders
                status_text = "❌ Payment Failed"
            
            # Get products in the order
            products = latest_order.products.all()
            product_list = [f"• {product.title}" for product in products[:3]]  # Show first 3 products
            
            return f"🚚 **Delivery Information**\n\n📦 Order #{latest_order.id}\n📅 Order Date: {latest_order.created_at.strftime('%B %d, %Y')}\n📊 Status: {status_text}\n⏰ Estimated Delivery: {delivery_date.strftime('%B %d, %Y')}\n\n📚 **Books Ordered:**\n" + "\n".join(product_list) + f"\n\n📋 **Delivery Timeline:**\n• Order Processing: 1-2 business days\n• Digital Delivery: Instant (after payment)\n• Total: 2-3 business days\n\n💡 **Note:** Since these are digital books, you'll receive instant access after payment confirmation!"
        
        else:
            # General order history
            order_list = []
            for i, order in enumerate(orders[:5], 1):  # Show last 5 orders
                if order.status == 'PAID':
                    status = "✅ Completed"
                elif order.status == 'PENDING':
                    status = "⏳ Pending Payment"
                else:
                    status = "❌ Failed"
                    
                order_list.append(f"{i}. Order #{order.id} - {order.created_at.strftime('%B %d, %Y')} - {status} - ${order.total_amount}")
            
            return f"📦 **Your Order History**\n\n" + "\n".join(order_list) + f"\n\nFor detailed order information and tracking, visit your account section!"
            
    except Exception as e:
        return "Sorry, there was an error accessing your order information. Please try again."


def extract_book_query(user_message):
    """
    Extract book-related query from user message
    """
    # Remove common words that don't help with search
    common_words = [
        'book', 'books', 'available', 'in stock', 'have', 'stock', 'search', 'find', 
        'looking', 'for', 'is', 'are', 'the', 'a', 'an', 'and', 'or', 'but', 'in', 
        'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'up', 'down', 'out',
        'about', 'like', 'want', 'need', 'can', 'you', 'help', 'me', 'check', 'see',
        'show', 'tell', 'give', 'get', 'buy', 'purchase', 'order', 'delivery',
        'price', 'cost', 'how much', 'costs', 'pricing', 'what', 'details', 'this',
        'that', 'these', 'those', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'shall', 'am', 'is', 'are', 'was', 'were',
        'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did'
    ]
    
    # Remove punctuation and convert to lowercase
    cleaned_message = re.sub(r'[^\w\s]', ' ', user_message.lower())
    
    # Split into words and filter out common words
    words = [word for word in cleaned_message.split() if word not in common_words and len(word) > 2]
    
    if words:
        # Join remaining words to form the search query
        return ' '.join(words)
    
    # Fallback: if no meaningful words found, look for capitalized words (likely book titles)
    capitalized_words = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', user_message)
    if capitalized_words:
        return ' '.join(capitalized_words)
    
    # Another fallback: look for quoted text (likely book titles)
    quoted_text = re.findall(r'"([^"]*)"', user_message)
    if quoted_text:
        return quoted_text[0]
    
    # Look for text after "about" or "details"
    about_match = re.search(r'(?:about|details?)\s+(.+)', user_message.lower())
    if about_match:
        return about_match.group(1).strip()
    
    return None


def get_book_categories():
    """
    Get all book categories from the database
    """
    try:
        categories = Category.objects.all()
        return [cat.name for cat in categories]
    except Exception:
        return []
