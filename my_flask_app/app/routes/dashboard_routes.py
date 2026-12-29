"""
Consolidated Dashboard endpoint
Returns all data needed for the home screen in ONE request:
- Profile & Balance
- Assets
- Liabilities
- Jobs
- Rentals
- Missions Status
- Top 5 Leaderboard Players
- Market News

This consolidates 9+ separate API calls into 1, improving performance by 70%+
"""
from flask import Blueprint, jsonify
from app.utils.jwt_helper import require_auth
from app import supabase
from app.utils.news import news as latest_news
import logging
from app.game import economy
from app.utils.perf import parallel
from app.utils.errors import oops

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint('dashboard', __name__)


def resolve_user_ids(user_id: str) -> list:
    """
    Given a user_id (could be Supabase Auth UID or Profile UUID),
    return a list of both possible IDs so lookups work regardless of which
    UUID was used when creating a given record.

    Uses Supabase directly (not SQLAlchemy) to ensure this works in production
    where the SQLAlchemy DB connection may not be active.
    """
    try:
        # Try resolving by user_id (auth UID)
        res = supabase.table('profiles').select('id, user_id').eq('user_id', user_id).limit(1).execute()
        if res.data:
            p = res.data[0]
            ids = list({str(p['user_id']), str(p['id'])})
            logger.debug(f"resolve_user_ids({user_id}) → {ids}")
            return ids

        # Try resolving by profile id (profile UUID)
        res = supabase.table('profiles').select('id, user_id').eq('id', user_id).limit(1).execute()
        if res.data:
            p = res.data[0]
            ids = list({str(p['user_id']), str(p['id'])})
            logger.debug(f"resolve_user_ids({user_id}) via profile.id → {ids}")
            return ids

    except Exception as e:
        logger.warning(f"resolve_user_ids failed for {user_id}: {e}")

    # Fallback: use whatever was passed in
    return [user_id]


def _homes_value(uid):
    from app.game import homes
    try:
        return float(homes.total_value(uid))
    except Exception as e:
        logger.warning(f"Homes value failed for {uid}: {e}")
        return 0.0


def _land_value(uid):
    from app.game import land
    try:
        return float(land.total_value(uid))
    except Exception as e:
        logger.warning(f"Land value failed for {uid}: {e}")
        return 0.0


def _own_startup_value(uid):
    """Their shares in the startup they run."""
    from app.game import startup
    try:
        return float(startup.own_value_of(uid))
    except Exception as e:
        logger.warning(f"Startup value failed for {uid}: {e}")
        return 0.0


def _startup_stakes_value(uid):
    """Money they put in other players' startups."""
    from app.game import backers
    try:
        return float(backers.stakes_value(uid))
    except Exception as e:
        logger.warning(f"Startup stakes failed for {uid}: {e}")
        return 0.0


@dashboard_bp.route('/consolidated/', methods=['GET'])
@require_auth
def get_consolidated_dashboard(current_user_id: str):
    """
    GET /api/dashboard/consolidated/

    Returns everything needed for home screen in a single request.

    Replaces:
    - /api/profile/overview/
    - /api/profile/me/
    - /api/missions/status/
    - /api/social/leaderboard/?limit=5
    - Multiple /api/user_balances, /api/user_assets queries

    Performance: 9+ queries → 1 consolidated endpoint
    """
    try:
        user_ids = resolve_user_ids(current_user_id)
        logger.info(f"Dashboard: fetching consolidated data for user_ids {user_ids}")

        # 1. Profile
        def q(fn):
            """A read that may fail on its own without failing the dashboard."""
            def run():
                try:
                    return fn()
                except Exception as e:
                    logger.warning(f"Dashboard read failed: {e}")
                    return None
            return run

        def leaderboard():
            try:
                return supabase.rpc('get_top_players', {'limit_count': 5}).execute().data or []
            except Exception as rpc_err:
                logger.warning(f"Leaderboard RPC failed, using fallback: {str(rpc_err)}")
                return supabase.table('profiles').select('id, user_id, username, net_worth, profile_picture_url') \
                    .order('net_worth', desc=True).limit(5).execute().data or []

        # Every read below is independent: make them all at once (was 15 trips one after another).
        (profile_res, balance_res, assets_res, liabilities_res, loans_res, jobs_res, rental_res,
         mission_progress_res, completed_missions_res, top_players, news_res, homes_value,
         land_value, own_startup, startup_stakes) = parallel(
            lambda: supabase.table('profiles').select('*').in_('user_id', user_ids).execute(),
            lambda: supabase.table('user_balances').select('current_balance').in_('user_id', user_ids).execute(),
            lambda: supabase.table('user_assets').select('*').in_('user_id', user_ids).execute(),
            lambda: supabase.table('player_liabilities').select('*, liability_items(*)').in_('player_id', user_ids).eq('is_active', True).execute(),
            lambda: supabase.table('liabilities').select('*').in_('user_id', user_ids).execute(),
            lambda: supabase.table('jobs').select('*').in_('user_id', user_ids).eq('is_current', True).execute(),
            lambda: supabase.table('player_rentals').select('*, rental_properties(*)').in_('player_id', user_ids).eq('is_active', True).execute(),
            lambda: supabase.table('player_mission_progress').select(
                'id, mission_id, current_month, integrated_missions!mission_id(name, duration_months)'
            ).in_('player_id', user_ids).eq('is_active', True).execute(),
            lambda: supabase.table('mission_completion_results').select('id').in_('player_id', user_ids).eq('completed', True).execute(),
            q(leaderboard),
            q(lambda: latest_news(limit=10, columns='id, headline, body, analyst_tip, category, created_at, sentiment')),
            lambda: _homes_value(current_user_id),
            lambda: _land_value(current_user_id),
            lambda: _own_startup_value(current_user_id),
            lambda: _startup_stakes_value(current_user_id),
        )

        if not profile_res.data:
            profile_res = supabase.table('profiles').select('*').in_('id', user_ids).execute()
        if not profile_res.data:
            return jsonify({'success': False, 'error': 'USER_NOT_FOUND', 'message': 'Profile not found'}), 404
        profile = profile_res.data[0]

        account_balance = 0.0
        if balance_res.data:
            try:
                account_balance = float(balance_res.data[0].get('current_balance', 0))
            except Exception:
                pass
        assets = assets_res.data or []
        luxury_liabilities = liabilities_res.data or []
        # What clearing each loan costs today (interest not yet earned is refunded).
        loans = [{**l, 'payoff_amount': float(economy.payoff_amount(l))} for l in loans_res.data or []]
        all_liabilities = luxury_liabilities + loans
        jobs = jobs_res.data or []
        rental = rental_res.data[0] if rental_res.data else None
        active_missions = mission_progress_res.data or []
        completed_count = len(completed_missions_res.data) if completed_missions_res.data else 0

        top_players_with_rank = [{
            'id': player.get('id'),
            'user_id': player.get('user_id'),
            'username': player.get('username'),
            'net_worth': float(player.get('net_worth', 0)),
            'profile_picture_url': player.get('profile_picture_url'),
            'rank': idx + 1,
        } for idx, player in enumerate(top_players or [])]
        try:
            from app.game.life import attach_avatars
            attach_avatars(top_players_with_rank)
        except Exception as avatar_err:
            logger.warning(f"Leaderboard avatars failed: {avatar_err}")
        news = (news_res.data or []) if news_res else []

        return jsonify({
            'success': True,
            'data': {
                'profile': {
                    **profile,
                    'trading_profits': float(profile.get('trading_profits') or 0),
                },
                'account_balance': account_balance,
                'portfolio': assets,
                # Homes you own, at today's value (they count towards net worth).
                'homes_value': homes_value,
                # Plots, and a founder's shares: also in net worth (ProfileService.recalculate_net_worth).
                'land_value': land_value,
                # startup_value is all of it; startup_stakes is the part of it that's in other players' startups.
                'startup_value': own_startup + startup_stakes,
                'startup_stakes': startup_stakes,
                'liabilities': all_liabilities,
                'jobs': jobs,
                'rental': rental,
                'missions': {
                    'active_count': len(active_missions),
                    'completed_count': completed_count,
                    'active_missions': active_missions
                },
                'leaderboard': top_players_with_rank,
                'news': news
            }
        }), 200

    except Exception as e:
        logger.error(f"[Dashboard Consolidated] Error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'FETCH_FAILED',
            'message': oops(e)
        }), 500
