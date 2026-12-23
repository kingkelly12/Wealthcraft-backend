"""
Rental management routes
Handles property rentals and move-outs with JWT authentication
"""
from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.utils.jwt_helper import require_auth
from app.services.balance_service import BalanceService
from app.schemas.rental_schema import RentalRequest, RentalResponse, MoveOutResponse
from app.utils.perf import parallel
from app import supabase
from app.utils.news import news
from app.utils.mission_constraints import enforce_mission_constraints
from decimal import Decimal
import os
import uuid
from datetime import datetime, timezone
from app.services.push_notification_service import ExpoPushService
from app.services.profile_service import ProfileService
from app.utils.background_task import run_in_background
from app.utils.db import fetch_one
from app.utils.errors import oops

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


rental_bp = Blueprint('rental', __name__)


def _listed():
    """
    What's for rent: the homes in home_listings (photos, bedrooms, descriptions; a trigger keeps
    rental_properties in step with them, migration 20261231000000), cheapest first. Old rentals with
    no home behind them aren't offered any more; their tenants keep them until they move.
    """
    rows = supabase.table('rental_properties').select('*').order('monthly_rent').execute().data or []
    return [r for r in rows if r.get('listed') is not False]


@rental_bp.route('/available/', methods=['GET'])
def get_available_rentals():
    """Get available rental properties"""
    try:
        return jsonify({'success': True, 'data': _listed()}), 200
    except Exception as e:
         return jsonify({'success': False, 'error': oops(e)}), 500

@rental_bp.route('/user/<user_id>/', methods=['GET'])
@require_auth
def get_user_rental(current_user_id: str, user_id: str):
    """Get specific user's active rental"""
    try:
        rental = get_current_rental_internal(user_id)
        return jsonify({'success': True, 'data': rental}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

def get_current_rental_internal(user_id):
    """Internal function to fetch current rental without require_auth injection"""
    from app import supabase
    if supabase is None:
        print(f"CRITICAL: Supabase client is None when fetching rental for user {user_id}")
        return None

    try:
        # Join with properties to get details
        user_ids = resolve_user_ids(user_id)
        response = supabase.table('player_rentals')\
            .select('*, rental_properties(*)')\
            .in_('player_id', user_ids)\
            .eq('is_active', True)\
            .maybe_single()\
            .execute()
        
        if response is None:
            print(f"WARNING: Supabase execute() returned None for user {user_id}")
            return None
            
        return response.data
    except Exception as e:
        print(f"Error fetching current rental for user {user_id}: {str(e)}")
        # Don't raise, just return None to allow the UI to handle it gracefully
        return None

@rental_bp.route('/current/', methods=['GET'])
@require_auth
def get_current_rental(current_user_id: str):
    """Get user's current active rental"""
    try:
        rental = get_current_rental_internal(current_user_id)
        return jsonify({'success': True, 'data': rental}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

@rental_bp.route('/overview/', methods=['GET'])
@require_auth
def get_rentals_overview(current_user_id: str):
    """Consolidated rental market and user status"""
    try:
        market_res, news_res = parallel(
            _listed,
            lambda: news('rentals'),
        )
        current = get_current_rental_internal(current_user_id)    # on this thread: it looks up your ids

        return jsonify({
            'success': True,
            'data': {
                'market': market_res,
                'current': current,
                'news': news_res.data or []
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


@rental_bp.route('/rent/', methods=['POST'])
@require_auth
def rent_property(current_user_id: str):
    """
    Rent a property
    
    This endpoint:
    1. Validates the request
    2. Checks for existing active rental
    3. Checks if user has sufficient funds for first month
    4. Deducts first month's rent
    5. Creates rental record
    6. Logs transaction
    """
    try:
        # Validate request
        data = RentalRequest(**request.json)
        
        # 1. Get property details
        property_response = fetch_one(supabase.table('rental_properties').select('*').eq('id', str(data.property_id)))
        if property_response.data and property_response.data.get('listed') is False:
            return jsonify({'success': False, 'error': 'NOT_LISTED',
                            'message': "That place isn't for rent any more. Pick one from the list."}), 409
        
        if not property_response.data:
            return jsonify({
                'success': False,
                'error': 'PROPERTY_NOT_FOUND',
                'message': f'Property {data.property_id} not found'
            }), 404
        
        property_data = property_response.data

        blocked = enforce_mission_constraints(current_user_id, 'rent_property')
        if blocked:
            return blocked

        # Evicted recently (Staybnb without the landlord's permission): the dearer places want references.
        from app.game import staybnb
        refs = staybnb.rent_blocked(current_user_id, property_data['monthly_rent'])
        if refs:
            return jsonify({'success': False, 'error': 'NEEDS_REFERENCES', 'message': refs}), 409

        # 2. Check for existing active rental
        current_rental = supabase.table('player_rentals').select('id').eq('player_id', current_user_id).eq('is_active', True).execute()
        
        if current_rental.data and len(current_rental.data) > 0:
            return jsonify({
                'success': False,
                'error': 'ALREADY_RENTING',
                'message': 'You are currently renting a property. You must move out before renting a new one.'
            }), 400
        
        # 3. Check if user has sufficient funds
        current_balance = BalanceService.get_current_balance(current_user_id)
        monthly_rent = Decimal(str(property_data['monthly_rent']))
        
        if current_balance < monthly_rent:
            return jsonify({
                'success': False,
                'error': 'INSUFFICIENT_FUNDS',
                'message': f"You don't have enough cash for the first month's rent. Need ${monthly_rent}, have ${current_balance}"
            }), 400
        
        # 4. Claim the rental first: the partial unique index (one active rental
        #    per player) rejects a concurrent second request BEFORE any money moves.
        rental_id = str(uuid.uuid4())
        try:
            supabase.table('player_rentals').insert({
                'id': rental_id,
                'player_id': current_user_id,
                'property_id': str(data.property_id),
                'monthly_rent': int(monthly_rent),  # INTEGER column
                'is_active': True,
                'rented_at': datetime.now(timezone.utc).isoformat()
            }).execute()
        except Exception as e:
            if '23505' in str(e) or 'duplicate' in str(e).lower():
                return jsonify({'success': False, 'error': 'ALREADY_RENTING',
                                'message': 'You are already renting a property. Move out first.'}), 400
            raise

        # 5. Charge the first month; release the claim if that fails
        try:
            balance_result = BalanceService.subtract_balance(
                user_id=current_user_id,
                amount=monthly_rent,
                reason=f"First month rent for {property_data['name']}",
                category='rent',
            )
        except Exception:
            supabase.table('player_rentals').delete().eq('id', rental_id).execute()
            raise

        # Renting somewhere new means you've moved out of any home you own:
        # it gets let out instead.
        from app.game import homes, roommates
        homes.stop_living_in_owned(current_user_id)
        # Your own place means you no longer share someone else's.
        roommates.end_all_for(current_user_id)
        staybnb.after_move(current_user_id)     # a listing at the home you just left closes

        # 6. Notify followers of rental in background
        # (User gets immediate toast feedback from API response)
        try:
            ExpoPushService.notify_followers_of_financial_move(
                supabase_client=supabase,
                user_id=current_user_id,
                move_type='rent_property',
                item_name=property_data['name'],
                amount=float(monthly_rent)
            )
        except Exception as e:
            print(f"Failed to queue follower notification of rental: {str(e)}")
        
        return jsonify({
            'success': True,
            'message': f'You have rented {property_data["name"]}!',
            'rental_id': uuid.UUID(rental_id),
            'new_balance': float(balance_result['new_balance']),
            'monthly_rent': float(monthly_rent)
        }), 200
        
    except ValidationError as e:
        return jsonify({
            'success': False,
            'error': 'VALIDATION_ERROR',
            'message': 'Invalid request data',
            'details': e.errors()
        }), 400
    except Exception as e:
        error_message = str(e)
        
        if 'Insufficient funds' in error_message:
            return jsonify({
                'success': False,
                'error': 'INSUFFICIENT_FUNDS',
                'message': error_message
            }), 400
        
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500


@rental_bp.route('/moveout/', methods=['POST'])
@rental_bp.route('/moveout/<rental_id>/', methods=['POST'])
@require_auth
def move_out(current_user_id: str, rental_id: str = None):
    """Move out of a rental property"""
    try:
        blocked = enforce_mission_constraints(current_user_id, 'rent_property')
        if blocked:
            return blocked

        # Support getting ID from body if not in URL
        if not rental_id:
            data = request.get_json() or {}
            rental_id = data.get('rental_id')
            
        if not rental_id:
             # Try to find active rental for user automatically if no ID provided
             current = fetch_one(supabase.table('player_rentals').select('id').eq('player_id', current_user_id).eq('is_active', True))
             if current.data:
                 rental_id = current.data['id']
             else:
                 return jsonify({'success': False, 'error': 'NO_ACTIVE_RENTAL', 'message': 'No active rental found to move out from'}), 400

        # Get rental details
        rental_response = fetch_one(supabase.table('player_rentals').select('*, rental_properties(name)').eq('id', rental_id).eq('player_id', current_user_id))
        
        if not rental_response.data:
            return jsonify({
                'success': False,
                'error': 'RENTAL_NOT_FOUND',
                'message': 'Rental not found or does not belong to you'
            }), 404
        
        rental = rental_response.data
        property_name = (rental.get('rental_properties') or {}).get('name', 'property')
        
        # Update rental to inactive
        supabase.table('player_rentals').update({
            'is_active': False,
            'ended_at': datetime.now(timezone.utc).isoformat()
        }).eq('id', rental_id).eq('player_id', current_user_id).execute()

        # Nobody is left to share the place: any roommate arrangement (and invite) ends with the lease.
        from app.game import roommates, staybnb
        roommates.end_all_for(current_user_id)
        staybnb.after_move(current_user_id)     # so does a room on Staybnb there

        # Notify followers of move-out in background
        # (User gets immediate toast feedback from API response)
        try:
            ExpoPushService.notify_followers_of_financial_move(
                supabase_client=supabase,
                user_id=current_user_id,
                move_type='move_out',
                item_name=property_name
            )
        except Exception as e:
            print(f"Failed to queue follower notification of moveout: {str(e)}")
        
        return jsonify({
            'success': True,
            'message': f'You have moved out of {property_name}'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500
