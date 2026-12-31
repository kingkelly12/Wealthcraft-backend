from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.services.liability_service import LiabilityService
from app.services.balance_service import BalanceService
from app.services.mentor_service import MentorService
from app.utils.jwt_helper import require_auth
from app.utils.ids import resolve_user_ids
from app.schemas.liability_schema import LiabilityPurchaseRequest, LiabilityPurchaseResponse, LiabilitySellResponse
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from app.services.push_notification_service import ExpoPushService
from app import supabase
from app.utils.news import news
from app.utils.perf import cached, parallel
from app.utils.mission_constraints import enforce_mission_constraints
from app.services.profile_service import ProfileService
import logging

logger = logging.getLogger(__name__)

from app.game import economy
from app.utils.errors import oops

liability_bp = Blueprint('liability', __name__)

def _items_for_sale():
    """The items to browse, the same for everyone (kept for a few minutes). Buying one reads its price again."""
    return cached('liability_items', lambda: supabase.table('liability_items').select('*').execute().data or [], client=supabase)


def get_active_liabilities_internal(user_id):
    """Internal function to fetch active liabilities (luxury + loans)"""
    try:
        user_ids = resolve_user_ids(user_id)
        # 1. Fetch luxury items and loans
        luxury_items, loans = parallel(
            lambda: supabase.table('player_liabilities').select('*, liability_items(*)').in_('player_id', user_ids).eq('is_active', True).execute().data or [],
            lambda: supabase.table('liabilities').select('*').in_('user_id', user_ids).execute().data or [])
        
        # 3. Normalize luxury items
        normalized_luxury = []
        for li in luxury_items:
            item = li.get('liability_items')
            # Handle case where join returns a list
            if isinstance(item, list) and len(item) > 0:
                item = item[0]
            
            if item:
                econ = economy.item_economics(item, li)
                normalized_luxury.append({
                    'id': li['id'],
                    'liability_id': li['liability_id'],
                    'name': item['name'],
                    'amount': li['current_value'] or li['purchase_price'],
                    'purchase_price': li['purchase_price'],
                    'current_value': li['current_value'],
                    'monthly_payment': econ['monthly_running'] or li['monthly_cost'],
                    'image_url': item.get('image_url'),
                    'category': 'luxury',
                    'type': 'lifestyle',
                    'item_category': item.get('category'),
                    'is_leased': bool(li.get('is_leased')),
                    'months_owned': li.get('months_owned') or 0,
                    'economics': econ,
                })
        
        # 4. Normalize liabilities from 'liabilities' table (Legacy Luxury + Loans)
        normalized_other = []
        for loan in loans:
            l_type = loan.get('liability_type', 'bank_loan')
            is_luxury = l_type == 'luxury'
            
            normalized_other.append({
                'id': loan['id'],
                'name': loan['name'] or ('P2P Loan' if l_type == 'p2p_loan' else 'Bank Loan'),
                'amount': loan.get('remaining_balance') or loan.get('remaining_amount') or loan['amount'],
                'monthly_payment': loan['monthly_payment'],
                'image_url': loan.get('image_url'), # Include image for both if exists
                'category': 'luxury' if is_luxury else 'loan',
                'type': 'lifestyle' if is_luxury else 'loan',
                'liability_type': l_type
            })
        
        return normalized_luxury + normalized_other
    except Exception as e:
        print(f"Error fetching active liabilities for user {user_id}: {str(e)}")
        raise e


@liability_bp.route('/purchase/', methods=['POST'])
@require_auth
def purchase_liability(current_user_id: str):
    """
    Purchase a lifestyle item (liability)
    
    This endpoint:
    1. Validates the request
    2. Checks if user has sufficient funds
    3. Deducts money from balance
    4. Creates the liability record
    5. Logs the transaction
    
    All operations are atomic - if any step fails, nothing is committed.
    An item on sale to this player (a Feed deal) is charged at the lower price, and is worth what was paid.
    """
    from app.game import showroom
    deal, bought = None, False
    try:
        # Validate request
        data = LiabilityPurchaseRequest(**(request.get_json(silent=True) or {}))
        
        # Get liability item details from database
        from app import db
        from app import supabase
        
        # Fetch liability item
        item_response = supabase.table('liability_items').select('*').eq('id', str(data.item_id)).limit(1).execute()
        
        if not item_response.data:
            return jsonify({
                'success': False,
                'error': 'ITEM_NOT_FOUND',
                'message': f'Liability item {data.item_id} not found'
            }), 404
        
        item = item_response.data[0]

        blocked = enforce_mission_constraints(current_user_id, 'buy_lifestyle_item')
        if blocked:
            return blocked

        purchase_price = Decimal(str(item['base_price']))
        monthly_cost = Decimal(str(item['monthly_cost'] or 0))
        deal = showroom.claim_deal(current_user_id, 'item', item['id'], purchase_price)
        saved = deal['saving'] if deal else Decimal('0')
        purchase_price -= saved
        if data.max_price is not None and purchase_price > data.max_price + Decimal('0.01'):
            return jsonify({'success': False, 'error': 'PRICE_CHANGED',
                            'message': f"That deal has ended. {item['name']} is ${purchase_price:,.0f} now."}), 409
        
        # Check if user has sufficient funds
        current_balance = BalanceService.get_current_balance(current_user_id)
        
        if current_balance < purchase_price:
            return jsonify({
                'success': False,
                'error': 'INSUFFICIENT_FUNDS',
                'message': f'Insufficient funds. You need ${purchase_price:,.2f} but only have ${current_balance:,.2f}'
            }), 400
        
        # Deduct balance
        balance_result = BalanceService.subtract_balance(
            user_id=current_user_id,
            amount=purchase_price,
            reason=f'Purchased {item["name"]}'
        )
        
        # Create player liability
        liability_id = str(uuid.uuid4())
        try:
            supabase.table('player_liabilities').insert({
                'id': liability_id,
                'player_id': current_user_id,
                'liability_id': str(data.item_id),
                'purchase_price': float(purchase_price),
                'monthly_cost': float(monthly_cost),
                'current_value': float(purchase_price),  # Initial value equals purchase price
                'is_active': True,
                'purchase_date': datetime.now(timezone.utc).isoformat()
            }).execute()
        except Exception:
            BalanceService.add_balance(user_id=current_user_id, amount=purchase_price, reason=f"Refund: {item['name']}", category='refund')
            raise
        bought = True

        # The debit above recalculated net worth before the item existed
        ProfileService.recalculate_net_worth(uuid.UUID(current_user_id))

        # Notify followers of liability purchase
        # (User gets immediate toast feedback from API response)
        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase,
            user_id=current_user_id,
            move_type='buy_liability',
            item_name=item['name'],
            amount=float(purchase_price)
        )

        try:
            trigger = MentorService.check_real_time_triggers(
                player_id=current_user_id,
                action='buy_liability',
                action_data={
                    'cost': float(purchase_price),
                    'item_name': item['name']
                }
            )
            
            if trigger:
                # Send mentor message to player (with push notification)
                MentorService.send_mentor_message(
                    player_id=current_user_id,
                    mentor_data=trigger,
                    metrics={},
                    supabase_client=supabase
                )
        except Exception as e:
            print(f"Failed to trigger mentor response: {str(e)}")
        
        response = LiabilityPurchaseResponse(
            success=True,
            message=f'Successfully purchased {item["name"]}' + (f'. You saved ${saved:,.2f}.' if saved else ''),
            saved=saved,
            liability_id=uuid.UUID(liability_id),
            new_balance=balance_result['new_balance'],
            purchase_price=purchase_price
        )
        
        return jsonify(response.model_dump(mode='json')), 200
        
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
    finally:
        if deal and not bought:
            showroom.give_back(current_user_id, deal)


@liability_bp.route('/active/', methods=['GET'])
@require_auth
def get_all_active_liabilities(current_user_id: str):
    """Get all active liabilities (alias for luxury/active)"""
    try:
        liabilities = get_active_liabilities_internal(current_user_id)
        return jsonify({'success': True, 'data': liabilities}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

@liability_bp.route('/user/<user_id>/', methods=['GET'])
@require_auth
def get_user_liabilities(current_user_id: str, user_id: str):
    """Get specific user's active liabilities"""
    try:
        liabilities = get_active_liabilities_internal(user_id)
        return jsonify({'success': True, 'data': liabilities}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


@liability_bp.route('/', methods=['GET'])
@require_auth
def get_all_liabilities(current_user_id: str):
    """Get all liabilities for user (loans + items)"""
    try:
        response = supabase.table('liabilities').select('*').eq('user_id', current_user_id).execute()
        return jsonify({'success': True, 'data': response.data}), 200
    except Exception as e:
         return jsonify({'success': False, 'error': oops(e)}), 500

@liability_bp.route('/luxury/overview/', methods=['GET'])
@require_auth
def get_luxury_overview(current_user_id: str):
    """
    Consolidated endpoint for Upgrade Lifestyle screen.
    Returns both available luxury items and user's current luxury assets.
    """
    try:
        from app.game import showroom
        catalog, live, all_active, balance, news_res = parallel(
            _items_for_sale,
            lambda: showroom.deals_for_list(current_user_id),
            lambda: get_active_liabilities_internal(current_user_id),
            lambda: BalanceService.get_current_balance(current_user_id),
            lambda: news('lifestyle'))
        deals = showroom.on_sale(live, 'item', {str(i['id']): i.get('base_price') for i in catalog})

        def on_show(i):     # on a deal, what it loses in value is counted from the lower price
            deal = deals.get(str(i['id']))
            if not deal:
                return {**i, 'economics': economy.item_economics(i)}
            return {**i, 'economics': economy.item_economics({**i, 'base_price': deal['deal_price']}), 'deal': deal}
        available_items = [on_show(i) for i in catalog]
        active_luxury = [li for li in all_active if li.get('category') == 'luxury']
        
        return jsonify({
            'success': True,
            'data': {
                'available': available_items,
                'active': active_luxury,
                'balance': float(balance),
                'news': news_res.data or []
            }
        }), 200
        
    except Exception as e:
        print(f"[Luxury Overview] Error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'FETCH_FAILED',
            'message': oops(e)
        }), 500


@liability_bp.route('/luxury/', methods=['GET'])
def get_luxury_items():
    """Get available luxury items"""
    try:
        return jsonify({'success': True, 'data': _items_for_sale()}), 200
    except Exception as e:
         return jsonify({'success': False, 'error': oops(e)}), 500

@liability_bp.route('/luxury/purchase/', methods=['POST'])
@require_auth
def purchase_luxury_item(current_user_id: str):
    """Alias used by the mobile app. Same logic as /purchase/ (which also sets
    current_value, so the item shows up correctly in net worth and resale)."""
    return purchase_liability.__wrapped__(current_user_id)  # skip re-running @require_auth

@liability_bp.route('/loan/', methods=['POST'])
@require_auth
def take_liability_loan(current_user_id: str):
    """Take a loan via liability service (Bank Loan Alias)"""
    # Redirect to loan blueprint logic if possible, or reimplement
    # Client uses this for 'takeLoan'.
    # I'll import the logic from loan_routes key function if I can, or just tell client to use /api/loans/apply?
    # Better to implement here to avoid client changes.
    from app.routes.loan_routes import apply_for_loan
    return apply_for_loan.__wrapped__(current_user_id)  # skip re-running @require_auth

@liability_bp.route('/pay/', methods=['POST'])
@require_auth
def pay_liability_loan(current_user_id: str):
    """Pay a loan via liability service"""
    data = request.json
    liability_id = data.get('liability_id')
    from app.routes.loan_routes import repay_loan
    return repay_loan.__wrapped__(current_user_id, liability_id)  # skip re-running @require_auth

@liability_bp.route('/luxury/active/', methods=['GET'])
@require_auth
def get_active_liabilities(current_user_id: str):
    """Get active luxury liabilities"""
    try:
        liabilities = get_active_liabilities_internal(current_user_id)
        return jsonify({'success': True, 'data': liabilities}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


@liability_bp.route('/sell/<liability_id>/', methods=['POST'])
@require_auth
def sell_liability(current_user_id: str, liability_id: str):
    """Sell a player's liability"""
    try:
        user_uuid = uuid.UUID(current_user_id)
        liability_uuid = uuid.UUID(liability_id)
        
        result = LiabilityService.sell_liability(liability_uuid, user_uuid)
        
        # Notify followers about the sale
        try:
            item_name = result.get('name', 'liability') if isinstance(result, dict) else 'liability'
            ExpoPushService.notify_followers_of_financial_move(
                supabase_client=supabase,
                user_id=current_user_id,
                move_type='sell_liability',
                item_name=item_name
            )
        except Exception as e:
            logger.error(f"Failed to notify followers of liability sale: {str(e)}")
        
        return jsonify({
            'message': 'Liability sold successfully',
            'data': result
        }), 200
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': oops(e)}), 500

@liability_bp.route('/preview/<liability_id>', methods=['GET'])
@require_auth
def get_depreciation_preview(current_user_id: str, liability_id: str):
    """Get depreciation preview for one of the caller's liabilities"""
    try:
        liability_uuid = uuid.UUID(liability_id)
        
        result = LiabilityService.get_depreciation_preview(liability_uuid, uuid.UUID(current_user_id))
        return jsonify(result), 200
    
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': oops(e)}), 500


@liability_bp.route('/luxury/<item_id>/lease/', methods=['POST'])
@require_auth
def lease_item(current_user_id: str, item_id: str):
    """
    Lease an item out for income, or take it back: {"leased": true|false}.
    While leased it earns its lease income (55-100% booked each month) but
    wears faster.
    """
    try:
        leased = bool((request.get_json(silent=True) or {}).get('leased'))
        user_ids = resolve_user_ids(current_user_id)
        row = supabase.table('player_liabilities').select('*, liability_items(*)').eq('id', item_id) \
            .in_('player_id', user_ids).eq('is_active', True).limit(1).execute().data
        if not row:
            return jsonify({'success': False, 'error': 'NOT_FOUND', 'message': "You don't own that."}), 404
        item = economy.item_of(row[0])
        if leased and float(item.get('lease_income') or 0) <= 0:
            return jsonify({'success': False, 'error': 'NOT_LEASABLE', 'message': f"Nobody leases a {item.get('name', 'that')}."}), 400
        supabase.table('player_liabilities').update({
            'is_leased': leased,
            'leased_since': datetime.now(timezone.utc).isoformat() if leased else None,
        }).eq('id', item_id).execute()
        econ = economy.item_economics(item, row[0])
        return jsonify({'success': True, 'data': {'id': item_id, 'is_leased': leased, 'economics': econ}}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500
