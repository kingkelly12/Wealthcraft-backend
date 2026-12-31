from app import db
from app.models.profile import Profile
from sqlalchemy.exc import IntegrityError
from typing import Optional
import contextlib
import contextvars
import uuid

# While a week is being processed, net worth is worked out once at the end instead of after every balance change
# (each one is ~8 database reads: a payday week made 30+ of them). None: not deferring; a set: who to recalculate.
_DEFERRED_NET_WORTH = contextvars.ContextVar('deferred_net_worth', default=None)


class ProfileService:
    @staticmethod
    def get_profile_by_user_id(user_id: uuid.UUID) -> Optional[Profile]:
        """Get profile by user ID"""
        return Profile.query.filter_by(user_id=user_id).first()

    @staticmethod
    def create_profile(user_id: uuid.UUID, username: str) -> Profile:
        """Create a new profile"""
        try:
            profile = Profile(
                user_id=user_id,
                username=username
            )
            db.session.add(profile)
            db.session.commit()
            return profile
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Profile already exists or username is taken")

    @staticmethod
    def update_profile(user_id: uuid.UUID, **kwargs) -> Optional[Profile]:
        """Update profile fields"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if not profile:
            return None

        allowed = {'username', 'profile_picture_url', 'has_completed_onboarding'}
        for key, value in kwargs.items():
            if key in allowed:
                setattr(profile, key, value)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValueError("Username is already taken")
        return profile

    @staticmethod
    def update_net_worth(user_id: uuid.UUID, net_worth: float) -> Optional[Profile]:
        """Update user's net worth"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if profile:
            profile.net_worth = net_worth
            db.session.commit()
        return profile

    @staticmethod
    @contextlib.contextmanager
    def deferred_net_worth(always=()):
        """
        Hold net worth recalculations inside the block, then do each player's once at the end (also on an error).
        always: players to recalculate at the end even if nothing asked (the week moves the market, for example).
        """
        if _DEFERRED_NET_WORTH.get() is not None:      # already deferring (nested): the outer block recalculates
            _DEFERRED_NET_WORTH.get().update(str(u) for u in always)
            yield
            return
        pending = {str(u) for u in always}
        token = _DEFERRED_NET_WORTH.set(pending)
        try:
            yield
        finally:
            _DEFERRED_NET_WORTH.reset(token)
            for uid in sorted(pending):
                ProfileService.recalculate_net_worth(uuid.UUID(uid))

    @staticmethod
    def flush_deferred_net_worth():
        """Inside a deferred block: recalculate now (for code that reads profiles.net_worth mid-week)."""
        pending = _DEFERRED_NET_WORTH.get()
        if not pending:
            return
        token = _DEFERRED_NET_WORTH.set(None)
        try:
            for uid in sorted(pending):
                ProfileService.recalculate_net_worth(uuid.UUID(uid))
        finally:
            _DEFERRED_NET_WORTH.reset(token)
        # (still pending: anything after this point changes it again, and the block's end recalculates)

    @staticmethod
    def recalculate_net_worth(user_id: uuid.UUID) -> float:
        """
        Calculates and updates the cached net_worth core field in the profiles table.
        This ensures the leaderboard (which reads from profiles.net_worth) is accurate.
        Inside deferred_net_worth() it only notes the player, and returns None.
        """
        pending = _DEFERRED_NET_WORTH.get()
        if pending is not None:
            pending.add(str(user_id))
            return None
        from app import supabase
        from app.services.balance_service import BalanceService

        try:
            from app.game import economy, homes, land, startup
            from app.utils.perf import parallel
            uid = str(user_id)

            # 2. Assets at their current value
            def assets():
                res = supabase.table('user_assets').select('value').eq('user_id', uid).execute()
                return sum(float(a.get('value') or 0) for a in (res.data or []))

            # 3. Lifestyle items you own outright still have a resale value: they
            #    are possessions, not debt. (The old code SUBTRACTED them, so buying
            #    a $10k watch cost $20k of net worth and selling it "made" $20k.)
            def items():
                res = supabase.table('player_liabilities').select('current_value, purchase_price') \
                    .eq('player_id', uid).eq('is_active', True).execute()
                return sum(float(i.get('current_value') or i.get('purchase_price') or 0) for i in (res.data or []))

            # 4. Debt actually owed (bank + P2P loans). The old code ignored loans,
            #    so borrowing raised net worth and topped the leaderboard.
            #    What counts is what clearing each loan costs today: the interest not yet earned is
            #    included in the balance but isn't owed (a mortgage would otherwise wipe out its home's value).
            def debt():
                res = supabase.table('liabilities').select('*').eq('user_id', uid).gt('remaining_balance', 0).execute()
                return sum(float(economy.payoff_amount(d)) for d in (res.data or []))

            # The seven parts are separate reads that don't depend on each other: ask for them all at once
            # (one round trip of waiting instead of seven; ending a week recalculates this every time).
            # 1 balance, 2 assets, 3 items, 4 debt, 5 homes, 6 land, 7 startup shares (half the last round's price).
            balance, assets_total, items_total, debt_total, homes_total, land_total, startup_total = parallel(
                lambda: float(BalanceService.get_current_balance(uid)),
                assets, items, debt,
                lambda: float(homes.total_value(user_id)),
                lambda: float(land.total_value(user_id)),
                lambda: float(startup.paper_value_of(user_id)),
            )

            net_worth = balance + assets_total + items_total + homes_total + land_total + startup_total - debt_total

            # 5. Update Profile
            ProfileService.update_net_worth(user_id, net_worth)
            
            return net_worth
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to recalculate net worth for {user_id}: {e}", exc_info=True)
            return 0.0

    @staticmethod
    def update_sanity(user_id: uuid.UUID, amount: int) -> Optional[Profile]:
        """Update user's sanity with clamping between 0-100"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if profile:
            new_sanity = max(0, min(100, profile.sanity + amount))
            profile.sanity = new_sanity
            db.session.commit()
        return profile

    @staticmethod
    def update_monthly_income(user_id: uuid.UUID, amount: float) -> Optional[Profile]:
        """Update user's base monthly income (permanent change from boosts)"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if profile:
            profile.base_monthly_income = float(profile.base_monthly_income or 0) + amount
            db.session.commit()
            # After updating base, recalculate total
            ProfileService.recalculate_monthly_income(user_id)
        return profile

    @staticmethod
    def recalculate_monthly_income(user_id: uuid.UUID) -> float:
        """
        Calculates and updates the cached monthly_income core field in the profiles table.
        This ensures the leaderboard and all screens show the true total income.
        """
        from app import supabase
        
        try:
            profile = Profile.query.filter_by(user_id=user_id).first()
            if not profile:
                return 0.0

            # 1. Get Base Income (salary boosts)
            base_income = float(profile.base_monthly_income or 0)
            
            # 2. Get Job Salaries (annual / 12)
            jobs_res = supabase.table('jobs').select('*').eq('user_id', str(user_id)).eq('is_current', True).execute()
            job_income = sum((float(j.get('salary') or 0) / 12.0) for j in (jobs_res.data or []) if j.get('kind', 'job') != 'gig')
            # Gigs pay weekly: count them as their monthly equivalent.
            job_income += sum(float(j.get('weekly_pay') or 0) * 52 / 12 for j in (jobs_res.data or []) if j.get('kind') == 'gig')
            
            # 3. Get Passive Income from Assets
            assets_res = supabase.table('user_assets').select('id, quantity, asset_type, name').eq('user_id', str(user_id)).execute()
            asset_income = 0.0
            grown = {}
            if any((a.get('asset_type') or '').lower() == 'business' for a in assets_res.data or []):
                from app.game import business_growth      # branches earn too
                grown = business_growth.of_player(user_id)
            
            if assets_res.data:
                # We need to map user_assets to the base assets to get their monthly_income
                asset_names = [a.get('name') for a in assets_res.data if a.get('name')]
                if asset_names:
                    base_assets_res = supabase.table('assets').select('name, monthly_income').in_('name', asset_names).execute()
                    base_assets_map = {a.get('name'): float(a.get('monthly_income') or 0) for a in (base_assets_res.data or [])}
                    
                    for ua in assets_res.data:
                        name = ua.get('name')
                        qty = float(ua.get('quantity') or 1)
                        monthly_yield = base_assets_map.get(name, 0.0)
                        asset_income += monthly_yield * qty * grown.get(str(ua.get('id')), (1, 1))[0]

            # 4. Final Calculation
            total_income = base_income + job_income + asset_income
            
            # 5. Update Profile
            profile.monthly_income = total_income
            db.session.commit()
            
            return total_income
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to recalculate monthly income for {user_id}: {e}", exc_info=True)
            return 0.0

    @staticmethod
    def update_credit_score(user_id: uuid.UUID, credit_score: int) -> Optional[Profile]:
        """Update user's credit score"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if profile:
            profile.credit_score = max(300, min(850, credit_score))  # Clamp between 300-850
            db.session.commit()
        return profile

    @staticmethod
    def update_trading_profits(user_id: uuid.UUID, amount: float) -> Optional[Profile]:
        """Update user's total trading profits (permanent change)"""
        profile = Profile.query.filter_by(user_id=user_id).first()
        if profile:
            profile.trading_profits = float(profile.trading_profits or 0) + amount
            db.session.commit()
        return profile
