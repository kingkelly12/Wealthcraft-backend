from flask import Blueprint, request, jsonify, current_app
from pydantic import ValidationError
from app.models.profile import Profile
from app.services.profile_service import ProfileService
from app.schemas.profile_schema import ProfileCreate, ProfileUpdate, ProfileResponse
from app.routes.rental_routes import get_current_rental_internal
from app.utils.perf import parallel
from app.utils.photos import allowed_profile_photo
from app import supabase
from app.utils.news import news
import uuid
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

def resolve_user_ids(user_id):
    """
    Given a user_id (could be Auth UID or Profile ID),
    return a list of both possible IDs to ensure robust matching across tables.
    """
    try:
        uuid_obj = uuid.UUID(user_id)
        # Try finding profile by user_id First
        profile = ProfileService.get_profile_by_user_id(uuid_obj)
        if profile:
            return [str(profile.user_id), str(profile.id)]
        
        # If not found, try finding by profile ID
        from app.models.profile import Profile
        profile = Profile.query.filter_by(id=uuid_obj).first()
        if profile:
            return [str(profile.user_id), str(profile.id)]
            
        return [user_id]
    except:
        return [user_id]

profile_bp = Blueprint('profile', __name__)

from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

@profile_bp.route('/me/', methods=['GET'])
@require_auth
def get_current_user_profile(current_user_id: str):
    """Get authenticated user's profile"""
    return get_profile(current_user_id)

def _name_answered(user_id: str):
    """They've picked a username: don't ask again. Best effort: the name itself is already saved."""
    try:
        supabase.table('username_prompts').update({'answered_at': datetime.now(timezone.utc).isoformat()}) \
            .eq('user_id', user_id).is_('answered_at', 'null').execute()
    except Exception:
        logger.exception('could not mark the username as picked for %s', user_id)


@profile_bp.route('/username/', methods=['GET'])
@require_auth
def username_prompt(current_user_id: str):
    """
    Does this player still have to pick a username? (app/username.tsx asks once, after the account exists.)
    reason: 'new' (we made the name up), 'email' (it's the front of their email address),
    'taken' (the one they chose was taken, so we added digits), or null: don't ask.
    """
    try:
        rows = supabase.table('username_prompts').select('reason').eq('user_id', current_user_id) \
            .is_('answered_at', 'null').limit(1).execute().data
        if not rows:
            return jsonify({'success': True, 'data': {'reason': None}}), 200
        profile = ProfileService.get_profile_by_user_id(uuid.UUID(current_user_id))
        if not profile:
            return jsonify({'success': True, 'data': {'reason': None}}), 200
        try:
            ideas = [i for i in (supabase.rpc('suggest_usernames', {'p_count': 8}).execute().data or []) if isinstance(i, str)]
        except Exception:
            logger.exception('suggest_usernames failed')
            ideas = []      # they can still type one
        return jsonify({'success': True, 'data': {'reason': rows[0]['reason'], 'username': profile.username, 'ideas': ideas}}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': 'FAILED', 'message': oops(e)}), 500


@profile_bp.route('/username/check/', methods=['GET'])
@require_auth
def username_check(current_user_id: str):
    """Is ?name= free? Their own name counts as free."""
    try:
        name = ProfileUpdate(username=(request.args.get('name') or '').strip()).username
        owner = Profile.query.filter_by(username=name).first()
        return jsonify({'success': True, 'data': {'free': owner is None or str(owner.user_id) == current_user_id}}), 200
    except ValidationError:
        return jsonify({'success': False, 'error': 'BAD_NAME', 'message': "That username won't work."}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': 'FAILED', 'message': oops(e)}), 500


@profile_bp.route('/dashboard/', methods=['GET'])
@require_auth
def get_dashboard_data(current_user_id: str):
    """Get dashboard data (profile, balance, etc.)"""
    try:
        from app.services.balance_service import BalanceService
        
        # Get profile
        profile = ProfileService.get_profile_by_user_id(uuid.UUID(current_user_id))
        if not profile:
             return jsonify({'error': 'Profile not found'}), 404
             
        # Get balance
        balance = BalanceService.get_current_balance(current_user_id)
        
        return jsonify({
            'success': True,
            'data': {
                'profile': profile.to_dict(),
                'balance': float(balance)
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

def _homes_for(uid):
    from app.game import homes
    try:
        return [homes._view(h) for h in homes.owned(uid)]
    except Exception as e:
        logger.warning(f"Homes for {uid} failed: {e}")
        return []


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _rich_badges(uid):
    try:
        from app.game import rich_list
        return rich_list.badges(uid)
    except Exception as e:
        logger.warning(f"Rich List badges failed: {e}")
        return []


def _founder_badges(uid):
    try:
        from app.game import startup
        return startup.founder_badges(uid)
    except Exception as e:
        logger.warning(f"Founder badges failed: {e}")
        return []


def _owned_grid(assets, liabilities, homes_list):
    """What a player owns, as tiles for the profile grid: homes, flex items and businesses."""
    tiles = []
    for h in homes_list:
        tiles.append({'kind': 'home', 'id': h.get('id'), 'name': h.get('name'), 'image_url': h.get('image_url'),
                      'category': h.get('home_type'), 'value': _num(h.get('value')),
                      'note': 'Lives here' if h.get('lives_in') else 'Let out'})
    for li in liabilities:
        item = li.get('liability_items') or {}
        if isinstance(item, list):
            item = item[0] if item else {}
        tiles.append({'kind': 'item', 'id': li.get('id'), 'name': item.get('name') or li.get('name') or 'Item',
                      'image_url': item.get('image_url'), 'category': item.get('category'),
                      'value': _num(li.get('current_value') if li.get('current_value') is not None else li.get('purchase_price')),
                      'note': 'Leased out' if li.get('is_leased') else None})
    ids = [a['asset_id'] for a in assets if a.get('asset_id')]
    listings = {}
    if ids:
        try:
            listings = {str(r['id']): r for r in supabase.table('assets').select('id, name, category, image_url').in_('id', ids).execute().data or []}
        except Exception as e:
            logger.warning(f"Asset listings for the profile grid failed: {e}")
    # The same business bought more than once (three dog walking crews) is one tile: "Dog Walking Crew ×3".
    grouped = {}
    for a in assets:
        row = listings.get(str(a.get('asset_id'))) or {}
        if (row.get('category') or a.get('asset_type') or '').lower() != 'business':
            continue
        name = row.get('name') or a.get('name')
        key = str(a.get('asset_id') or name)
        count = int(_num(a.get('quantity')) or 1)
        if key in grouped:
            grouped[key]['value'] += _num(a.get('value'))
            grouped[key]['count'] += count
            continue
        grouped[key] = {'kind': 'business', 'id': a.get('id'), 'name': name, 'image_url': row.get('image_url'),
                        'category': 'business', 'value': _num(a.get('value')), 'note': None, 'count': count}
    for t in grouped.values():
        if t['count'] > 1:
            t['name'] = f"{t['name']} ×{t['count']}"
        del t['count']
        tiles.append(t)
    tiles.sort(key=lambda t: -t['value'])
    return tiles


def _investment_tiles(assets, owner_ids):
    """
    Stocks, crypto, funds, bonds... as tiles for the profile grid (after homes, items and businesses):
    name, value, and this week's move in the owner's own market (app/game/market.py).
    """
    ids = [a['asset_id'] for a in assets if a.get('asset_id')]
    listings = {}
    if ids:
        try:
            listings = {str(r['id']): r for r in supabase.table('assets').select('id, name, category, image_url, price')
                        .in_('id', ids).execute().data or []}
        except Exception as e:
            logger.warning(f"Asset listings for the investment tiles failed: {e}")
    moves = {}
    try:
        from app.game import market
        traded = list(listings.values())
        for uid in owner_ids:   # the player's market lives under their auth id
            for aid, p in market.view(uid, traded).items():
                if p['change'] or aid not in moves:
                    moves[aid] = p['change_pct']
    except Exception as e:
        logger.warning(f"Weekly moves for the investment tiles failed: {e}")
    tiles = []
    for a in assets:
        row = listings.get(str(a.get('asset_id'))) or {}
        category = (row.get('category') or a.get('asset_type') or '').lower()
        if category == 'business':
            continue
        tiles.append({'kind': 'investment', 'id': a.get('id'), 'name': row.get('name') or a.get('name') or 'Investment',
                      'image_url': row.get('image_url'), 'category': category or None, 'value': _num(a.get('value')),
                      'note': None, 'change_pct': moves.get(str(a.get('asset_id')))})
    tiles.sort(key=lambda t: -t['value'])
    return tiles


@profile_bp.route('/overview/', methods=['GET'])
@require_auth
def get_comprehensive_dashboard(current_user_id: str):
    """
    ULTIMATE CONSOLIDATION: Returns everything for the home/profile screen.
    Reduces up to 8 separate calls to 1.
    Optimized to avoid redundant resolve_user_ids calls.
    """
    from app.game import economy
    from app.routes.dashboard_routes import _land_value, _own_startup_value, _startup_stakes_value
    try:
        # Check if we're looking at another user's profile
        target_user_id = request.args.get('user_id', current_user_id)
        
        # Resolve user IDs ONCE at the start
        user_ids = resolve_user_ids(target_user_id)
        logger.info(f"Dashboard Overview: fetching data for user_ids {user_ids}")

        # 1. Profile
        profile = None
        for uid in user_ids:
            try:
                profile = ProfileService.get_profile_by_user_id(uuid.UUID(uid))
                if profile: break
            except: continue
            
        if not profile:
             # Fallback: try to fetch by profile ID directly if user_id lookup failed
             from app.models.profile import Profile
             profile = Profile.query.filter((Profile.user_id.in_(user_ids)) | (Profile.id.in_(user_ids))).first()

        # 2. Balance
        from app.services.balance_service import BalanceService
        balance = BalanceService.get_current_balance(target_user_id)
        
        # Standardize balance to float
        try:
            balance = float(balance)
        except:
            balance = 0.0

        # Everything below is read from Supabase side by side.
        net_worth = profile.net_worth if profile else 0
        someone_else = str(target_user_id) != str(current_user_id)

        def liabilities_of():
            try:
                return supabase.table('player_liabilities').select('*, liability_items(*)').in_('player_id', user_ids).eq('is_active', True).execute().data or []
            except Exception:  # without the relationship
                return supabase.table('player_liabilities').select('*').in_('player_id', user_ids).eq('is_active', True).execute().data or []

        def rental_of():
            try:
                res = supabase.table('player_rentals').select('*, rental_properties(*)').in_('player_id', user_ids) \
                    .eq('is_active', True).maybe_single().execute()
                return res.data if res else None
            except Exception as e:
                logger.warning(f"Error fetching rental for user {target_user_id}: {str(e)}")
                return None

        # You and them: do you follow them, do they follow you (not on your own profile)
        def relationship_of():
            if not someone_else:
                return None
            try:
                is_following = bool(supabase.table('user_follows').select('id').eq('follower_id', current_user_id)
                                    .in_('following_id', user_ids).limit(1).execute().data)
                follows_you = bool(supabase.table('user_follows').select('id').in_('follower_id', user_ids)
                                   .eq('following_id', current_user_id).limit(1).execute().data)
                return {'is_following': is_following, 'follows_you': follows_you}
            except Exception as e:
                logger.warning(f"Relationship lookup failed: {e}")
                return None

        # Their relationship status and children, from their life story (app/game/story.py)
        def love_of():
            try:
                from app.game import story
                d = story.blank()
                for uid in user_ids:
                    found, version = story.load(uid)
                    if version is not None:
                        d = found
                        break
                clock = supabase.table('player_game_clock').select('week').in_('user_id', user_ids).limit(1).execute().data
                week = int(clock[0]['week']) if clock else 1
                return {**story.love_status(d, week), 'family': story.family_status(d, week), 'partner': story.partner_card(d, week)}
            except Exception as e:
                logger.warning(f"Relationship status lookup failed: {e}")
                return None

        # Their timeline: what they bought, sold, started and quit
        def activity_of():
            try:
                return supabase.table('player_activity').select('id, kind, emoji, text, amount, profit, created_at') \
                    .in_('user_id', user_ids).order('created_at', desc=True).limit(30).execute().data or []
            except Exception as e:
                logger.warning(f"Activity lookup failed: {e}")
                return []

        (assets, liabilities, jobs, rental, followers_res, following_res, rank_res,
         relationship, activity, love, land_value, startup_value, stakes_value) = parallel(
            lambda: supabase.table('user_assets').select('*').in_('user_id', user_ids).execute().data or [],
            liabilities_of,
            lambda: supabase.table('jobs').select('*').in_('user_id', user_ids).eq('is_current', True).execute().data or [],
            rental_of,
            lambda: supabase.table('user_follows').select('id', count='exact').in_('following_id', user_ids).execute(),
            lambda: supabase.table('user_follows').select('id', count='exact').in_('follower_id', user_ids).execute(),
            lambda: supabase.table('profiles').select('id', count='exact').gt('net_worth', net_worth).execute(),
            relationship_of,
            activity_of,
            love_of,
            lambda: _land_value(target_user_id),
            lambda: _own_startup_value(target_user_id),
            lambda: _startup_stakes_value(target_user_id),
        )
        rank = (rank_res.count or 0) + 1

        # 8d. The balance sheet: what they own and what they owe. It adds up to their net worth, so it counts the
        #     same things the same way (ProfileService.recalculate_net_worth).
        homes_list = _homes_for(target_user_id)
        try:
            loans = supabase.table('liabilities').select('*').in_('user_id', user_ids).execute().data or []
        except Exception as e:
            logger.warning(f"Debt lookup failed: {e}")
            loans = []
        owned = _owned_grid(assets, liabilities, homes_list)
        investments = sum(_num(a.get('value')) for a in assets) - sum(t['value'] for t in owned if t['kind'] == 'business')
        # What a player put in others' startups is theirs to know: a company's page names its backers, never their amounts
        # (backers.company_page). On someone else's profile it's counted in their investments, so the cards still add up.
        own_profile = str(current_user_id) in {str(u) for u in user_ids}
        shown_stakes = stakes_value if own_profile else 0.0
        balance_sheet = {
            'cash': float(balance),
            'investments': round(max(investments, 0) + stakes_value - shown_stakes, 2),
            'businesses': round(sum(t['value'] for t in owned if t['kind'] == 'business'), 2),
            'homes': round(sum(t['value'] for t in owned if t['kind'] == 'home'), 2),
            'possessions': round(sum(t['value'] for t in owned if t['kind'] == 'item'), 2),
            'land': round(land_value, 2),
            # Their shares in the startup they run (at half the last round's price). Money they put in other players'
            # startups is separate, or a backer would look like a founder. Only on your own profile.
            'startup': round(startup_value, 2),
            'startup_stakes': round(shown_stakes, 2),
            # What clearing the loans costs today: interest not yet earned isn't owed.
            'debt': round(sum(max(float(economy.payoff_amount(l)), 0) for l in loans), 2),
        }

        # 9. Education (Enrolled & Completed Courses)
        try:
            education_res = supabase.table('user_courses').select('*, courses(*)').in_('user_id', user_ids).execute()
            education = education_res.data or []
        except:
            education_res = supabase.table('user_courses').select('*').in_('user_id', user_ids).execute()
            education = education_res.data or []
        
        return jsonify({
            'success': True,
            'data': {
                'profile': profile.to_dict() if profile else None,
                'balance': float(balance),
                'assets': assets,
                # Investments as grid tiles (the app shows them after the owned grid's other tiles).
                'investments': _investment_tiles(assets, user_ids),
                'liabilities': liabilities,
                # Cars, boats, aircraft and luxury pieces to show off.
                'showcase': economy.showcase(liabilities),
                # Homes they own (and whether they live in one).
                'homes': homes_list,
                # Tiles for the profile grid, their timeline, and what they own vs owe.
                'owned': owned,
                'activity': activity,
                # The Rich List issue they're on now: [{list, emoji, title, rank}] (app/game/rich_list.py).
                'rich_list': _rich_badges(target_user_id),
                'founder_badges': _founder_badges(target_user_id),
                'balance_sheet': balance_sheet,
                'relationship': relationship,
                # Relationship status {'emoji', 'text', 'stage'} ("💍 Engaged to Amani") and their children
                # {'family': "👧 Neema (6) · 👦 Leo (2)" or None}, and their partner's card {'partner': {name, avatar,
                # stage_label, together, living_together, details...} or None} (story.partner_card).
                'love': love,
                'jobs': jobs,
                'rental': rental,
                'education': education,
                'stats': {
                    'followers': followers_res.count or 0,
                    'following': following_res.count or 0,
                    'rank': rank
                },
                'news': news('profile').data or []
            }
        }), 200
    except Exception as e:
        logger.error(f"[Dashboard Overview] Error: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': oops(e)}), 500

@profile_bp.route('/income/', methods=['GET'])
@require_auth
def get_income(current_user_id: str):
    """Get user's monthly income"""
    try:
        profile = ProfileService.get_profile_by_user_id(uuid.UUID(current_user_id))
        if not profile:
            return jsonify({'success': False, 'error': 'Profile not found'}), 404
            
        return jsonify({'success': True, 'data': float(profile.monthly_income)}), 200
    except Exception as e:
         return jsonify({'success': False, 'error': oops(e)}), 500

@profile_bp.route('/net-worth/', methods=['GET'])
@require_auth
def get_net_worth(current_user_id: str):
    """Get user's net worth"""
    try:
        profile = ProfileService.get_profile_by_user_id(uuid.UUID(current_user_id))
        if not profile:
            return jsonify({'success': False, 'error': 'Profile not found'}), 404
            
        return jsonify({'success': True, 'data': float(profile.net_worth)}), 200
    except Exception as e:
         return jsonify({'success': False, 'error': oops(e)}), 500

@profile_bp.route('/ping/', methods=['PUT'])
@require_auth
def ping_activity(current_user_id: str):
    """Lightweight endpoint specifically to update last_active_at"""
    try:
        from app import db
        from app.models.profile import Profile
        from datetime import datetime, timezone
        
        user_uuid = uuid.UUID(current_user_id)
        
        # We execute a direct update query to avoid loading the whole model and locking
        Profile.query.filter_by(user_id=user_uuid).update({
            'last_active_at': datetime.now(timezone.utc)
        })
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Activity updated'}), 200
    except Exception as e:
        from app import db
        db.session.rollback()
        return jsonify({'success': False, 'error': oops(e)}), 500

@profile_bp.route('/<user_id>/', methods=['GET'])
@require_auth
def get_user_profile(current_user_id: str, user_id: str):
    """Get any player's public profile"""
    return get_profile(user_id)


def get_profile(user_id: str):
    """Get user profile by user ID"""
    try:
        from app.services.balance_service import BalanceService
        user_uuid = uuid.UUID(user_id)
        profile = ProfileService.get_profile_by_user_id(user_uuid)
        
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        
        # Fetch balance and inject into response
        balance = 0
        try:
            balance = float(BalanceService.get_current_balance(user_id))
        except Exception as e:
            print(f"Failed to fetch balance for profile: {e}")
            
        profile_dict = profile.to_dict()
        profile_dict['account_balance'] = balance
        
        return jsonify({
            'success': True,
            'data': profile_dict
        }), 200
    
    except ValueError as e:
        return jsonify({'error': 'Invalid user ID format'}), 400
    except Exception as e:
        return jsonify({'error': oops(e)}), 500

@profile_bp.route('/', methods=['POST'])
@require_auth
def create_profile(current_user_id: str):
    """
    Create the caller's profile if the signup trigger didn't.
    (Normally public.handle_new_user() creates it on sign-up.)
    """
    try:
        data = ProfileCreate(**{**(request.get_json(silent=True) or {}), 'user_id': current_user_id})
        profile = ProfileService.create_profile(uuid.UUID(current_user_id), data.username)
        response = ProfileResponse.model_validate(profile.to_dict())
        return jsonify(response.model_dump()), 201

    except ValidationError as e:
        return jsonify(e.errors()), 400
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception:
        logger.exception('create_profile failed')
        return jsonify({'error': 'Internal Server Error'}), 500

@profile_bp.route('/<user_id>/', methods=['PUT'])
@require_auth
def update_profile(current_user_id: str, user_id: str):
    """Update the caller's own profile (cosmetic fields only)."""
    if user_id != current_user_id:
        return jsonify({'success': False, 'error': 'FORBIDDEN', 'message': 'You can only edit your own profile'}), 403
    try:
        data = ProfileUpdate(**(request.get_json(silent=True) or {}))
        update_data = {k: v for k, v in data.model_dump().items() if v is not None}
        photo = update_data.get('profile_picture_url')
        if photo is not None and not allowed_profile_photo(photo, user_id, current_app.config.get('SUPABASE_URL')):
            return jsonify({'success': False, 'error': 'BAD_PHOTO', 'message': 'Upload a photo from the app to use it as your picture.'}), 400

        profile = ProfileService.update_profile(uuid.UUID(user_id), **update_data)
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        if 'username' in update_data:
            _name_answered(user_id)

        response = ProfileResponse.model_validate(profile.to_dict())
        return jsonify(response.model_dump()), 200

    except ValidationError as e:
        return jsonify(e.errors()), 400
    except ValueError as e:
        # Username uniqueness violations surface here
        return jsonify({'error': str(e)}), 400
    except Exception:
        logger.exception('update_profile failed')
        return jsonify({'error': 'Internal Server Error'}), 500
