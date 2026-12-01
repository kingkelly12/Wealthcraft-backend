"""
Market news for the screens that show a few headlines (jobs, rentals, investments, bank, lifestyle,
profile, home). News is decoration: if it can't be read, the screen gets no headlines instead of failing.
The market_news table was deleted on 2026-12-01, which took every profile down until this existed;
the screens now work with or without it.
"""
import logging
from types import SimpleNamespace

logger = logging.getLogger(__name__)

# The table was deleted (PGRST205 "Could not find the table"): stop asking, until the server restarts.
_gone = False


def news(category=None, limit=3, columns='*'):
    """The latest headlines, as a query result (`.data`), or an empty one."""
    global _gone
    from app import supabase
    if _gone:
        return SimpleNamespace(data=[])
    try:
        q = supabase.table('market_news').select(columns)
        if category:
            q = q.eq('category', category)
        return q.order('created_at', desc=True).limit(limit).execute()
    except Exception as e:
        if 'PGRST205' in str(e):
            _gone = True
            logger.info('No market_news table: news is off.')
        else:
            logger.warning(f'Market news unavailable ({category or "all"}): {e}')
        return SimpleNamespace(data=[])
