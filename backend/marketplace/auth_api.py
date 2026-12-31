"""Registration and session authentication for AgriVest's existing user tables."""
import json
import re
from functools import wraps

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from types import SimpleNamespace
from marketplace.sql_db import one, insert, execute

ROLES = {'farmer': 'FARMER', 'investor': 'INVESTOR', 'buyer': 'BUYER'}
USER_SELECT = 'SELECT User_ID AS pk, Name AS name, Email AS email, Password_Hash AS password_hash, Phone AS phone, Address AS address FROM `USER`'

def find_user(column, value):
    condition = 'User_ID = %s' if column == 'id' else 'LOWER(Email) = LOWER(%s)'
    row = one(USER_SELECT + ' WHERE ' + condition, [value])
    return SimpleNamespace(**row) if row else None
SESSION_USER = 'agrivest_user_id'
SESSION_HASH = 'agrivest_password_signature'
# Use an encoded dummy hash for unknown email addresses to avoid fast failure.
DUMMY_HASH = make_password('not-a-real-account')


def failure(message, status=400, errors=None):
    result = {'error': message}
    if errors:
        result['fields'] = errors
    return JsonResponse(result, status=status)


def csrf_failure(request, reason=''):
    return failure('CSRF verification failed. Request a new CSRF token and retry.', 403)


def parse_json(request):
    if request.content_type != 'application/json':
        raise ValidationError('Send a JSON object with Content-Type: application/json.')
    if len(request.body) > 16384:
        raise ValidationError('Request body is too large.')
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeError):
        raise ValidationError('Invalid JSON.')
    if not isinstance(data, dict):
        raise ValidationError('Expected a JSON object.')
    return data


def role_profile(user):
    matches = []
    for role, table in ROLES.items():
        # Table names come exclusively from this fixed role mapping, never user input.
        row = one(f'SELECT * FROM `{table}` WHERE User_ID = %s', [user.pk])
        if row is not None:
            matches.append((role, SimpleNamespace(**row)))
    return matches[0] if len(matches) == 1 else (None, None)


def public_user(user, role, profile):
    info = {'id': user.pk, 'name': user.name, 'email': user.email,
            'phone': user.phone, 'address': user.address, 'role': role}
    if role == 'farmer':
        info['profile'] = {'farming_experience': profile.farming_experience,
                           'verification_status': profile.verification_status}
    elif role == 'investor':
        info['profile'] = {'occupation': profile.occupation,
                           'investment_preference': profile.investment_preference}
    else:
        info['profile'] = {'buyer_type': profile.buyer_type}
    return info


def password_signature(user):
    return salted_hmac('agrivest.session.password', user.password_hash, algorithm='sha256').hexdigest()


def authenticate_request(request):
    user_id = request.session.get(SESSION_USER)
    signature = request.session.get(SESSION_HASH)
    if not isinstance(user_id, int) or not isinstance(signature, str):
        return None, None, None
    user = find_user('id', user_id)
    if user is None or not constant_time_compare(signature, password_signature(user)):
        request.session.flush()
        return None, None, None
    role, profile = role_profile(user)
    if role is None:
        request.session.flush()
        return None, None, None
    return user, role, profile


def require_auth(*allowed_roles):
    """Reusable authorization decorator for feature APIs; attaches user and role."""
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user, role, profile = authenticate_request(request)
            if user is None:
                return failure('Authentication required.', 401)
            if allowed_roles and role not in allowed_roles:
                return failure('This action is not available for your role.', 403)
            request.agrivest_user = user
            request.agrivest_role = role
            request.agrivest_profile = profile
            return view(request, *args, **kwargs)
        return wrapped
    return decorate


def text_field(data, key, errors, maximum, required=True):
    value = data.get(key)
    if value is None and not required:
        return None
    if not isinstance(value, str):
        errors[key] = 'Enter a text value.'
        return None
    value = value.strip()
    if not value:
        if required:
            errors[key] = 'This field is required.'
        return None
    if len(value) > maximum:
        errors[key] = f'Use no more than {maximum} characters.'
    return value


def validate_registration(data):
    errors = {}
    name = text_field(data, 'name', errors, 120)
    email = text_field(data, 'email', errors, 254)
    if email:
        email = email.lower()
        try:
            validate_email(email)
        except ValidationError:
            errors['email'] = 'Enter a valid email address.'
    phone = text_field(data, 'phone', errors, 25)
    if phone and not re.fullmatch(r'\+?[0-9][0-9 ()-]{6,24}', phone):
        errors['phone'] = 'Enter a valid phone number.'
    address = text_field(data, 'address', errors, 255, required=False)
    role = data.get('role')
    if not isinstance(role, str) or role not in ROLES:
        errors['role'] = 'Choose farmer, investor, or buyer.'
    password = data.get('password')
    if not isinstance(password, str) or len(password) > 128:
        errors['password'] = ['Enter a password of at most 128 characters.']
    else:
        try:
            validate_password(password, SimpleNamespace(username=name or "", email=email or "", first_name="", last_name="", _meta=SimpleNamespace(get_field=lambda key: SimpleNamespace(verbose_name=key.replace("_", " ")))))
        except ValidationError as exc:
            errors['password'] = exc.messages
    details = {}
    if role == 'farmer':
        experience = data.get('farming_experience', 0)
        if type(experience) is not int or not 0 <= experience <= 100:
            errors['farming_experience'] = 'Enter a whole number from 0 to 100.'
        else:
            details = {'farming_experience': experience, 'verification_status': 'Pending'}
    elif role == 'investor':
        details = {'occupation': text_field(data, 'occupation', errors, 120, False),
                   'investment_preference': text_field(data, 'investment_preference', errors, 255, False)}
    elif role == 'buyer':
        details = {'buyer_type': text_field(data, 'buyer_type', errors, 50)}
    return errors, {'name': name, 'email': email, 'phone': phone, 'address': address}, role, password, details


@never_cache
@require_GET
@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({'csrf_token': get_token(request)})


@never_cache
@require_POST
@csrf_protect
def register(request):
    try:
        data = parse_json(request)
    except ValidationError as exc:
        return failure(exc.messages[0])
    errors, values, role, password, details = validate_registration(data)
    if errors:
        return failure('Please correct the registration details.', errors=errors)
    if find_user('email', values['email']) is not None:
        return failure('An account with this email already exists.', 409)
    try:
        with transaction.atomic():
            uid = insert('INSERT INTO `USER` (Name, Email, Phone, Address, Password_Hash) VALUES (%s,%s,%s,%s,%s)', [values['name'], values['email'], values['phone'], values['address'], make_password(password)])
            if role == 'farmer':
                execute('INSERT INTO FARMER (User_ID, Farming_Experience, Verification_Status) VALUES (%s,%s,%s)', [uid, details['farming_experience'], details['verification_status']])
            elif role == 'investor':
                execute('INSERT INTO INVESTOR (User_ID, Occupation, Investment_Preference) VALUES (%s,%s,%s)', [uid, details['occupation'], details['investment_preference']])
            else:
                execute('INSERT INTO BUYER (User_ID, Buyer_Type) VALUES (%s,%s)', [uid, details['buyer_type']])
            user = find_user('id', uid)
            _, profile = role_profile(user)
    except IntegrityError:
        if find_user('email', values['email']) is not None:
            return failure('An account with this email already exists.', 409)
        raise
    return JsonResponse({'user': public_user(user, role, profile)}, status=201)


def login_rate_limited(request):
    # Development-only local-memory throttle, not a distributed production limiter.
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    key = f'agrivest:login:{ip}'
    if cache.add(key, 1, timeout=300):
        return False
    try:
        return cache.incr(key) > 30
    except ValueError:
        cache.set(key, 1, timeout=300)
        return False


@never_cache
@require_POST
@csrf_protect
def login(request):
    if login_rate_limited(request):
        return failure('Too many login attempts. Try again in five minutes.', 429)
    try:
        data = parse_json(request)
    except ValidationError as exc:
        return failure(exc.messages[0])
    email, password = data.get('email'), data.get('password')
    if not isinstance(email, str) or not isinstance(password, str) or len(email) > 254 or len(password) > 128:
        return failure('Invalid email or password.', 401)
    user = find_user('email', email.strip())
    valid = check_password(password, user.password_hash if user else DUMMY_HASH)
    if user is None or not valid:
        return failure('Invalid email or password.', 401)
    role, profile = role_profile(user)
    if role is None:
        return failure('Account role is invalid. Contact support.', 403)
    request.session.flush()
    request.session[SESSION_USER] = user.pk
    request.session[SESSION_HASH] = password_signature(user)
    rotate_token(request)
    return JsonResponse({'user': public_user(user, role, profile), 'csrf_token': get_token(request)})


@never_cache
@require_GET
@require_auth()
def me(request):
    return JsonResponse({'user': public_user(request.agrivest_user, request.agrivest_role, request.agrivest_profile)})


@never_cache
@require_POST
@csrf_protect
def logout(request):
    request.session.flush()
    rotate_token(request)
    return JsonResponse({'message': 'Logged out.', 'csrf_token': get_token(request)})
