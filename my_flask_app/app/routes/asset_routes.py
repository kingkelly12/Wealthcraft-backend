from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.utils.jwt_helper import require_auth
from app.utils.ids import resolve_user_ids
from app.services.balance_service import BalanceService
from app.services.mentor_service import MentorService
from app.schemas.asset_schema import AssetPurchase
from app.utils.perf import parallel
from app import supabase
from app.utils.news import news
from app.utils.mission_constraints import enforce_mission_constraints
from decimal import Decimal, ROUND_DOWN
import uuid
from app.services.push_notification_service import ExpoPushService
import logging
from app.services.profile_service import ProfileService
from app.utils.errors import oops

asset_bp = Blueprint('asset', __name__)

logger = logging.getLogger(__name__)


VOLATILE_TYPES = ('stocks', 'crypto', 'forex')

# Money you can't take back out for a while, in game years (52 weeks each).
# Buying more of a holding restarts the clock on all of it.
LOCK_YEARS = {'private_capital': 3}

# Bought by the dollar, in fractions (0.0167 BTC): coins, shares, currencies and everyday funds, as real
# brokers sell them. Hedge funds and private capital stay whole "tickets" (that's their lesson), and
# businesses and property are one each.
FRACTIONAL = ('stocks', 'investments', 'crypto', 'forex', 'bonds', 'funds', 'mutual_funds', 'special_funds')
QTY_STEP = Decimal('0.00000001')   # units are counted to 8 places, like satoshis
MIN_BUY = Decimal('1.00')          # the smallest fractional buy, so nobody buys dust
CENT = Decimal('0.01')


def _finite(x):
    """A finite Decimal from what the client sent, or None ('abc', NaN, Infinity, true)."""
    if isinstance(x, bool):
        return None
    try:
        d = Decimal(str(x))
    except Exception:
        return None
    return d if d.is_finite() else None


def fmt_qty(q):
    """0.01666666 -> '0.01666666', 2.50000000 -> '2.5', 3 -> '3'."""
    q = Decimal(str(q)).quantize(QTY_STEP).normalize()
    return format(q, 'f')


def _how_many(data, asset, unit_price, balance):
    """(quantity, error message). A dollar amount (or max: all the cash) becomes units, rounded down so it
    never costs more than asked; units are whole except where FRACTIONAL."""
    fractional = (asset.get('category') or '') in FRACTIONAL
    if data.max or data.amount is not None:
        if not fractional:
            return None, f"{asset.get('name')} is bought whole, one at a time."
        if unit_price <= 0:
            return None, 'This has no price right now.'
        spend = (balance if data.max else Decimal(str(data.amount))).quantize(CENT, rounding=ROUND_DOWN)
        if spend < MIN_BUY:
            return None, (f"You need at least ${MIN_BUY:.0f} to buy." if data.max else f"The smallest buy is ${MIN_BUY:.0f}.")
        qty = (spend / unit_price).quantize(QTY_STEP, rounding=ROUND_DOWN)
        return (qty, None) if qty > 0 else (None, f"The smallest buy is ${MIN_BUY:.0f}.")
    qty = Decimal(str(data.quantity if data.quantity is not None else 1))
    if not fractional:
        if qty != qty.to_integral_value():
            return None, f"{asset.get('name')} is bought whole, one at a time."
        return qty, None
    qty = qty.quantize(QTY_STEP, rounding=ROUND_DOWN)
    # The $1 floor is for slices: one whole coin is always fine, even a $0.20 one.
    if qty <= 0 or (qty != qty.to_integral_value() and unit_price * qty < MIN_BUY):
        return None, f"The smallest buy is ${MIN_BUY:.0f}."
    return qty, None


def _game_week(user_id) -> int:
    rows = supabase.table('player_game_clock').select('week').eq('user_id', str(user_id)).limit(1).execute().data
    return int(rows[0]['week']) if rows else 1


def _weeks_locked(holding, week) -> int:
    return max(int(holding.get('locked_until_week') or 0) - week, 0)


def _asset_type_for(category: str) -> str:
    return {
        'real_estate': 'property',
        'business': 'business',   # not market-priced: appreciates monthly like property
        'stocks': 'stocks',
        'investments': 'stocks',
        # Funds and bonds are priced by the market, like stocks.
        'bonds': 'stocks',
        'funds': 'stocks',
        'mutual_funds': 'stocks',
        'special_funds': 'stocks',
        'hedge_funds': 'stocks',
        'private_capital': 'stocks',
        'crypto': 'crypto',
        'forex': 'forex',
    }.get(category or '', 'property')


@asset_bp.route('/purchase/', methods=['POST'])
@require_auth
def purchase_asset(current_user_id: str):
    """
    Purchase an asset. The wallet is debited atomically first (adjust_balance
    refuses to overdraw); if writing the holding then fails, the debit is refunded.
    A business on sale to this player (a Feed deal) is charged at the lower price, and is worth what was paid.
    """
    deal, bought = None, False
    try:
        data = AssetPurchase(**(request.get_json(silent=True) or {}))

        asset_response = supabase.table('assets').select('*').eq('id', data.asset_id).limit(1).execute()
        if not asset_response.data:
            return jsonify({
                'success': False,
                'error': 'ASSET_NOT_FOUND',
                'message': f'Asset {data.asset_id} not found'
            }), 404

        asset = asset_response.data[0]
        # Your market's price (it moves with your game weeks: app/game/market.py).
        from app.game import market as game_market
        unit_price = game_market.price_of(current_user_id, asset)
        balance_now = BalanceService.get_current_balance(current_user_id) if data.max else Decimal('0')
        quantity, problem = _how_many(data, asset, unit_price, Decimal(str(balance_now)))
        if problem:
            return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': problem}), 400
        total_price = (unit_price * quantity).quantize(CENT)
        if total_price <= 0:
            return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'Quantity too small'}), 400

        asset_type = _asset_type_for(asset.get('category'))

        blocked = enforce_mission_constraints(current_user_id, 'buy_asset', {'category': asset.get('category'), 'asset_type': asset_type})
        if blocked:
            return blocked

        saved = Decimal('0')
        if asset_type == 'business':
            from app.game import showroom
            deal = showroom.claim_deal(current_user_id, 'business', asset['id'], unit_price)
            if deal:                                    # one unit at the deal's price
                saved = deal['saving']
                total_price -= saved
                unit_price = (total_price / quantity).quantize(CENT)
        if data.max_price is not None and total_price > Decimal(str(data.max_price)) + CENT:
            return jsonify({'success': False, 'error': 'PRICE_CHANGED',
                            'message': f"That deal has ended. {asset['name']} is ${total_price:,.0f} now."}), 409

        # 1. Debit first (atomic, cannot overdraw)
        balance_result = BalanceService.subtract_balance(
            user_id=current_user_id,
            amount=total_price,
            reason=f'Purchased {fmt_qty(quantity)} {asset["name"]}',
            category='asset_purchase',
        )

        # 2. Create or stack the holding; refund if this fails
        try:
            years = LOCK_YEARS.get(asset.get('category'))
            lock = {'locked_until_week': _game_week(current_user_id) + years * 52} if years else {}
            existing = None
            if asset_type in VOLATILE_TYPES:
                existing_response = supabase.table('user_assets').select('*') \
                    .eq('user_id', current_user_id).eq('name', asset['name']).limit(1).execute()
                existing = existing_response.data[0] if existing_response.data else None

            if existing:
                old_qty = Decimal(str(existing.get('quantity') or 0))
                old_basis = Decimal(str(existing.get('purchase_price') or 0)) * old_qty
                new_quantity = old_qty + quantity
                supabase.table('user_assets').update({
                    'quantity': float(new_quantity),
                    'value': float(new_quantity * unit_price),
                    # weighted-average cost basis per unit
                    # 8 places, not cents: a $0.20 coin rounded to $0.20 from $0.2037 would misstate the profit.
                    'purchase_price': float(((old_basis + total_price) / new_quantity).quantize(QTY_STEP)),
                    'asset_id': asset['id'],
                    **lock,
                }).eq('id', existing['id']).execute()
                result_asset_id = existing['id']
            else:
                new_quantity = quantity
                insert_response = supabase.table('user_assets').insert({
                    'user_id': current_user_id,
                    'asset_id': asset['id'],
                    'name': asset['name'],
                    'asset_type': asset_type,
                    'value': float(total_price),
                    'purchase_price': float(unit_price),
                    'quantity': float(quantity),
                    **lock,
                }).execute()
                result_asset_id = insert_response.data[0]['id'] if insert_response.data else None
        except Exception:
            logger.exception('Asset write failed after debit; refunding %s', current_user_id)
            BalanceService.add_balance(current_user_id, total_price, f'Refund: failed purchase of {asset["name"]}', category='refund')
            raise
        bought = True

        ProfileService.recalculate_monthly_income(uuid.UUID(current_user_id))
        ProfileService.recalculate_net_worth(uuid.UUID(current_user_id))

        # A business is one to run, not just hold: followers hear they started running it, and the tap
        # shows them businesses they could start (push_notification_service.DISCOVER).
        from app.game import economy
        is_business = economy.is_business(asset.get('category'))
        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase,
            user_id=current_user_id,
            move_type='start_business' if is_business else 'buy_asset',
            item_name=asset['name'],
            amount=float(total_price),
            asset_id=asset.get('id') if is_business else None,
        )

        try:
            trigger = MentorService.check_real_time_triggers(
                player_id=current_user_id,
                action='buy_asset',
                action_data={'cost': float(total_price), 'asset_name': asset['name'], 'quantity': float(quantity)}
            )
            if trigger:
                MentorService.send_mentor_message(
                    player_id=current_user_id, mentor_data=trigger, metrics={}, supabase_client=supabase
                )
        except Exception as e:
            logger.warning(f"Failed to trigger mentor response: {e}")

        return jsonify({
            'success': True,
            'message': f'Bought {fmt_qty(quantity)} {asset["name"]} for ${total_price:,.2f}' + (f'. You saved ${saved:,.2f}.' if saved else ''),
            'saved': float(saved),
            'asset_id': result_asset_id,
            'new_balance': float(balance_result['new_balance']),
            'total_cost': float(total_price),
            'quantity': float(new_quantity),
            'bought': float(quantity),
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
            # Say how far short the player is, so the app can offer a loan for the gap.
            needed = locals().get('total_price')
            have = BalanceService.get_current_balance(current_user_id) if needed is not None else None
            short = max(Decimal('0'), needed - have) if needed is not None else None
            return jsonify({
                'success': False,
                'error': 'INSUFFICIENT_FUNDS',
                'message': (f"You're ${short:,.0f} short. Borrow from the bank or a friend and let it pay you back."
                            if short else 'Insufficient funds for this purchase'),
                'data': {'needed': float(needed), 'balance': float(have), 'short': float(short)} if short is not None else None,
            }), 400
        logger.exception('purchase_asset failed')
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500
    finally:
        if deal and not bought:      # it didn't go through: the deal is still theirs to use
            from app.game import showroom
            showroom.give_back(current_user_id, deal)


@asset_bp.route('/marketplace/', methods=['GET'])
def get_marketplace_assets():
    """Get all marketplace assets (public endpoint)"""
    try:
        category = request.args.get('category')
        
        query = supabase.table('assets').select('*')
        if category:
            query = query.eq('category', category)
        
        response = query.execute()
        return jsonify({'success': True, 'data': response.data or []}), 200
    
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

@asset_bp.route('/overview/', methods=['GET'])
@require_auth
def get_assets_overview(current_user_id: str):
    """Consolidated marketplace and user portfolio status"""
    from app.game import economy
    try:
        user_ids = resolve_user_ids(current_user_id)
        logger.info(f"Assets Overview: fetching data for user_ids {user_ids}")
        
        # The market, your profile snippet and the latest headlines, read side by side.
        category = request.args.get('category')

        def market():
            query = supabase.table('assets').select('*')
            if category:
                query = query.eq('category', category)
            return query.execute()

        market_res, profile_res, news_res = parallel(
            market,
            lambda: supabase.table('profiles').select('user_id, username, profile_picture_url, sanity, net_worth')
            .in_('user_id', user_ids).execute(),
            lambda: news(limit=5),
        )
        profile = profile_res.data[0] if profile_res.data else None
        portfolio = get_user_assets_internal(current_user_id)     # on this thread: it looks up your ids

        # Traded assets show your market's price and this week's move.
        from app.game import market as game_market
        businesses = [a for a in market_res.data or [] if economy.is_business(a.get('category'))]
        mine, recent, week, on_sale = parallel(
            lambda: game_market.view(current_user_id, market_res.data or []),
            lambda: game_market.recent_events(current_user_id, 3),
            lambda: _game_week(current_user_id),
            lambda: _business_deals(current_user_id, businesses),
        )
        listings = []
        for a in market_res.data or []:
            p = mine.get(str(a['id']))
            if p:
                a = {**a, 'price': float(p['price']), 'price_change': p['change'], 'price_change_percent': p['change_pct']}
            if (a.get('category') or '').lower() in game_market.TRADED:
                drift, vol = game_market.params(a)
                a['expected_growth_pct'] = round(drift * 100, 1)
                a['volatility_pct'] = round(vol * 100)
            if str(a['id']) in on_sale:
                a = {**a, 'deal': on_sale[str(a['id'])]}
            listings.append({**a, 'lock_years': LOCK_YEARS.get(a.get('category')), 'income': economy.income_figures(a.get('monthly_income'), 1, a.get('price'), a.get('category'), a.get('risk_level'), a.get('name'))})
        events = [{'headline': f"{e['emoji']} {e['title']}", 'body': e['body'],
                   'analyst_tip': 'Big swings are normal. Selling in a panic is how most people lose money.',
                   'market_mood': 'Crash' if (e.get('shock_pct') or 0) < 0 else 'Boom',
                   'market_mood_emoji': e['emoji'], 'created_at': e.get('created_at')}
                  for e in recent]

        return jsonify({
            'success': True,
            'data': {
                'market': listings,
                'portfolio': portfolio or [],
                'profile': profile,
                'news': events + (news_res.data or []),
                'mood': game_market.mood(market_res.data or [], mine, recent, week),
            }
        }), 200
    except Exception as e:
        logger.error(f"Overview error: {str(e)}")
        return jsonify({'success': False, 'error': oops(e)}), 500


def _business_deals(user_id, businesses):
    if not businesses:
        return {}
    from app.game import showroom
    return showroom.on_sale(showroom.deals_for_list(user_id), 'business', {str(a['id']): a.get('price') for a in businesses})


def _grown_businesses(holdings):
    """{holding id: (how much bigger than when you bought it, what a buyer pays as a multiple of its value)}."""
    mine = [h for h in holdings if (h.get('asset_type') or '').lower() == 'business']
    if not mine:
        return {}
    try:
        from app.game import business_growth
        return business_growth.of_player(mine[0]['user_id'])
    except Exception as e:      # shown at its plain size rather than not at all
        logger.error(f"Reading how far {mine[0].get('user_id')}'s businesses have grown failed: {e}")
        return {}


def with_income_figures(holdings):
    """Add income per week / month / year, yield and expected growth to each holding."""
    from app.game import economy
    names = list({h.get('name') for h in holdings if h.get('name')})
    if not names:
        return holdings
    catalog = supabase.table('assets').select('name, monthly_income, category, risk_level').in_('name', names).execute().data or []
    by_name = {a['name']: a for a in catalog}
    grown = _grown_businesses(holdings)
    for h in holdings:
        a = by_name.get(h.get('name'), {})
        size, factor = grown.get(str(h.get('id')), (1, 1))      # branches earn more; one that runs itself sells for more
        if factor > 1:
            h['sells_for'] = round(float(h.get('value') or 0) * factor, 2)
        monthly = float(a.get('monthly_income') or 0) * size if size != 1 else a.get('monthly_income')
        h['income'] = economy.income_figures(monthly, h.get('quantity') or 1,
                                             h.get('purchase_price'), a.get('category') or h.get('asset_type'), a.get('risk_level'), h.get('name'))
    return holdings


def get_user_assets_internal(user_id):
    """Internal function to fetch user assets without require_auth injection"""
    try:
        user_ids = resolve_user_ids(user_id)
        response = supabase.table('user_assets').select('*').in_('user_id', user_ids).execute()
        holdings = response.data or []
        if any(h.get('locked_until_week') for h in holdings):
            week = _game_week(user_id)
            for h in holdings:
                h['locked_weeks_left'] = _weeks_locked(h, week)
        return with_income_figures(holdings)
    except Exception as e:
        logger.error(f"Error fetching assets for user {user_id}: {str(e)}")
        raise e

@asset_bp.route('/user/', methods=['GET'])
@require_auth
def get_user_assets(current_user_id: str):
    """Get all assets owned by the authenticated user"""
    try:
        assets = get_user_assets_internal(current_user_id)
        return jsonify({'success': True, 'data': assets}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


@asset_bp.route('/', methods=['GET'])
def get_all_assets():
    """Get all available assets (public)"""
    return get_marketplace_assets()

@asset_bp.route('/portfolio/', methods=['GET'])
@require_auth
def get_portfolio(current_user_id: str):
    """Get authenticated user's portfolio (alias for /user)"""
    try:
        assets = get_user_assets_internal(current_user_id)
        return jsonify({'success': True, 'data': assets}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

@asset_bp.route('/portfolio/<user_id>/', methods=['GET'])
@require_auth
def get_user_portfolio(current_user_id: str, user_id: str):
    """Get specific user's portfolio"""
    try:
        assets = get_user_assets_internal(user_id)
        return jsonify({'success': True, 'data': assets}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500

@asset_bp.route('/sell/', methods=['POST'])
@asset_bp.route('/sell/<asset_id>/', methods=['POST'])
@require_auth
def sell_asset(current_user_id: str, asset_id: str = None):
    """
    Sell all or part of a holding.

    Body (all optional when asset_id is in the URL):
        { "asset_id": "<user_assets.id>", "quantity": <number> }   # omit quantity = sell everything
        or { "fraction": 0.25 }                                      # a share of the holding (0 < f <= 1)

    The holding is claimed atomically (conditional delete/update on the quantity
    we read) BEFORE money is credited, so two concurrent sell requests can't
    both get paid for the same shares.
    """
    try:
        body = request.get_json(silent=True) or {}
        asset_id = asset_id or body.get('asset_id')
        if not asset_id:
            return jsonify({'success': False, 'error': 'MISSING_ID', 'message': 'asset_id is required'}), 400

        blocked = enforce_mission_constraints(current_user_id, 'sell_asset')
        if blocked:
            return blocked

        user_ids = resolve_user_ids(current_user_id)
        asset_response = supabase.table('user_assets').select('*').eq('id', asset_id).in_('user_id', user_ids).execute()
        if not asset_response.data:
            return jsonify({
                'success': False,
                'error': 'ASSET_NOT_FOUND',
                'message': 'Asset not found or does not belong to you'
            }), 404

        asset = asset_response.data[0]
        if asset.get('locked_until_week'):
            left = _weeks_locked(asset, _game_week(current_user_id))
            if left:
                return jsonify({'success': False, 'error': 'LOCKED',
                                'message': f"{asset.get('name')} is locked for {left} more game week{'s' if left != 1 else ''}."}), 400
        held_qty = Decimal(str(asset.get('quantity') or 1))
        cost_basis_unit = Decimal(str(asset.get('purchase_price') or 0))

        sell_qty = held_qty
        if body.get('quantity') is not None:
            sell_qty = _finite(body['quantity'])
            if sell_qty is None or sell_qty <= 0:
                return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'Quantity must be positive'}), 400
            sell_qty = min(sell_qty.quantize(QTY_STEP, rounding=ROUND_DOWN), held_qty)
            if sell_qty <= 0:
                return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'That is too little to sell.'}), 400
        elif body.get('fraction') is not None:
            fraction = _finite(body['fraction'])
            if fraction is None or not (Decimal('0') < fraction <= 1):
                return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'Sell between 0% and 100% of it.'}), 400
            sell_qty = held_qty if fraction == 1 else (held_qty * fraction).quantize(QTY_STEP, rounding=ROUND_DOWN)
            if sell_qty <= 0:
                return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'That is too little to sell.'}), 400

        # Unit sale price: live market price for volatile assets, appreciated value otherwise.
        if asset.get('asset_type') in VOLATILE_TYPES:
            from app.game import market as game_market
            listing = supabase.table('assets').select('*').eq('id', asset['asset_id']).limit(1).execute() if asset.get('asset_id') \
                else supabase.table('assets').select('*').eq('name', asset.get('name')).limit(1).execute()
            unit_price = game_market.price_of(current_user_id, listing.data[0]) if listing.data else cost_basis_unit
            category = (listing.data[0].get('category') if listing.data else None) or ''
        else:
            unit_price = Decimal(str(asset.get('value') or 0)) / held_qty
            # A business that runs without its owner is worth more to a buyer (app/game/business_growth.py).
            if (asset.get('asset_type') or '').lower() == 'business':
                unit_price *= Decimal(str(_grown_businesses([asset]).get(str(asset['id']), (1, 1))[1]))
            category = ''
        # Whole things are sold whole: no half a house, no slice of a hedge-fund ticket left behind.
        if sell_qty < held_qty and category not in FRACTIONAL and sell_qty != sell_qty.to_integral_value():
            return jsonify({'success': False, 'error': 'VALIDATION_ERROR',
                            'message': f"{asset.get('name', 'This')} is sold whole, not in parts."}), 400

        # Nothing too small to sell left behind: a crumb worth under a cent goes with the rest.
        if sell_qty < held_qty and (held_qty - sell_qty) * unit_price < CENT:
            sell_qty = held_qty
        sale_value = (unit_price * sell_qty).quantize(Decimal('0.01'))
        profit = ((unit_price - cost_basis_unit) * sell_qty).quantize(Decimal('0.01'))

        # 1. Atomically claim the shares
        if sell_qty >= held_qty:
            claim = supabase.table('user_assets').delete() \
                .eq('id', asset_id).eq('quantity', float(held_qty)).execute()
        else:
            remaining = held_qty - sell_qty
            claim = supabase.table('user_assets').update({
                'quantity': float(remaining),
                'value': float((Decimal(str(asset.get('value') or 0)) / held_qty * remaining).quantize(Decimal('0.01')))
                if (asset.get('asset_type') or '').lower() == 'business' else float((unit_price * remaining).quantize(Decimal('0.01'))),
            }).eq('id', asset_id).eq('quantity', float(held_qty)).execute()
        if not claim.data:
            return jsonify({
                'success': False,
                'error': 'CONFLICT',
                'message': 'This holding changed while you were selling. Refresh and try again.'
            }), 409

        # 2. Pay out
        balance_result = BalanceService.add_balance(
            user_id=current_user_id,
            amount=sale_value,
            reason=f'Sold {fmt_qty(sell_qty)} {asset.get("name", "asset")}',
            category='asset_sale',
        ) if sale_value > 0 else {'new_balance': BalanceService.get_current_balance(current_user_id)}

        try:
            user_uuid = uuid.UUID(current_user_id)
            ProfileService.update_trading_profits(user_uuid, float(profit))
            ProfileService.recalculate_monthly_income(user_uuid)
        except Exception as e:
            logger.error(f"Failed to update trading profits for user {current_user_id}: {e}")

        if (asset.get('asset_type') or '').lower() == 'business':
            try:
                from app.game import business, business_growth
                business_growth.redeal(current_user_id)     # it's off this week's card
                if sell_qty >= held_qty:
                    business.close_texts(current_user_id, asset['id'])
            except Exception as e:      # answering one is refused anyway (cast.reply)
                logger.warning(f"Closing the texts of a sold business of {current_user_id} failed: {e}")

        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase,
            user_id=current_user_id,
            move_type='sell_asset',
            item_name=asset.get('name', 'asset'),
            amount=float(sale_value),
            profit=float(profit)
        )

        try:
            trigger = MentorService.check_real_time_triggers(
                player_id=current_user_id,
                action='sell_assets',
                action_data={
                    'amount': float(sale_value),
                    'asset_name': asset.get('name'),
                    'profit': float(profit),
                    'percentage_sold': float(sell_qty / held_qty),
                }
            )
            if trigger:
                MentorService.send_mentor_message(
                    player_id=current_user_id, mentor_data=trigger, metrics={}, supabase_client=supabase
                )
        except Exception as e:
            logger.warning(f"Failed to trigger mentor response: {e}")

        return jsonify({
            'success': True,
            'message': (f'Sold all your {asset.get("name", "asset")} for ${sale_value:,.2f}' if sell_qty >= held_qty
                        else f'Sold {fmt_qty(sell_qty)} {asset.get("name", "asset")} for ${sale_value:,.2f}'),
            'sale_value': float(sale_value),
            'profit': float(profit),
            'quantity_sold': float(sell_qty),
            'new_balance': float(balance_result['new_balance'])
        }), 200

    except Exception as e:
        logger.exception('sell_asset failed')
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500
