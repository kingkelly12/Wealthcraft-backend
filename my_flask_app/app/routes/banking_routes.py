from flask import Blueprint, jsonify
from app import supabase
from app.utils.news import news
from app.utils.perf import parallel
from app.utils.ids import resolve_user_ids
from app.utils.jwt_helper import require_auth
from app.services.balance_service import BalanceService
import logging
from app.utils.errors import oops

logger = logging.getLogger(__name__)

banking_bp = Blueprint('banking', __name__)

@banking_bp.route('/overview/', methods=['GET'])
@require_auth
def get_banking_overview(current_user_id: str):
    try:
        user_ids = resolve_user_ids(current_user_id)
        logger.info(f"Banking Overview: fetching data for user_ids {user_ids}")
        
        def rows(query):
            return lambda: query.execute().data or []

        def find_profile():
            """By either id, with the balance alongside."""
            for col in ('user_id', 'id'):
                found = supabase.table('profiles').select('*, user_balances(current_balance)').in_(col, user_ids).execute()
                if found and found.data:
                    return found.data[0]
            return None

        def live_balance():
            try:
                return float(BalanceService.get_current_balance(current_user_id))
            except Exception as e:
                logger.warning(f"Banking Overview: balance of {current_user_id} not read: {e}")
                return None

        def portfolio():
            from app.routes.asset_routes import with_income_figures
            return with_income_figures(supabase.table('user_assets').select('*').in_('user_id', user_ids).execute().data or [])

        # Nothing here needs another's answer, so they're all asked at once.
        profile, account_balance, assets, liabilities, jobs, transactions, bank_loans, p2p_loans, news_res = parallel(
            find_profile,
            live_balance,
            portfolio,
            rows(supabase.table('player_liabilities').select('*, liability_items(*)').in_('player_id', user_ids).eq('is_active', True)),
            rows(supabase.table('jobs').select('*').in_('user_id', user_ids).eq('is_current', True)),
            rows(supabase.table('transactions').select('*').in_('user_id', user_ids).order('created_at', desc=True).limit(20)),
            # The bank's own offers (nobody has borrowed them)
            rows(supabase.table('bank_loans').select('*').is_('borrower_id', 'null')),
            # Player loans on offer, with the lender's name (the full foreign key name: profiles is linked more than once)
            rows(supabase.table('p2p_loans').select('*, profiles!p2p_loans_lender_id_fkey(username)').eq('status', 'pending')
                 .neq('lender_id', current_user_id).or_(f'offered_to.is.null,offered_to.eq.{current_user_id}')),
            lambda: news('banking'),
        )
        if not profile:
            # Last resort: the model, over the other connection
            from app.models.profile import Profile
            found = Profile.query.filter((Profile.user_id.in_(user_ids)) | (Profile.id.in_(user_ids))).first()
            if not found:
                logger.error(f"Banking Overview: Profile not found for user_ids {user_ids}")
                return jsonify({'success': False, 'error': 'USER_NOT_FOUND', 'message': f'Profile not found for {current_user_id}'}), 404
            profile = {**found.to_dict(), 'user_balances': [{'current_balance': account_balance or 0.0}]}
        if account_balance is None:     # the copy that came with the profile
            try:
                held = profile['user_balances']
                account_balance = float((held[0] if isinstance(held, list) else held)['current_balance'])
            except Exception:
                account_balance = 0.0

        return jsonify({
            'success': True,
            'data': {
                'profile': profile,
                'account_balance': account_balance,
                'portfolio': assets,
                'liabilities': liabilities,
                'jobs': jobs,
                'transactions': transactions,
                'bank_offers': bank_loans,
                'p2p_offers': p2p_loans,
                'news': news_res.data or []
            }
        }), 200
        
    except Exception as e:
        print(f"[Banking Overview] Error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'FETCH_FAILED',
            'message': oops(e)
        }), 500
