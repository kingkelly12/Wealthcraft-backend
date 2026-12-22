"""What a player sees when something breaks on our side."""
import logging

logger = logging.getLogger('app.errors')

SOMETHING_WENT_WRONG = 'Something went wrong on our side. Try again.'


def oops(e: BaseException) -> str:
    """
    Log the real error (with its traceback) for us, and give the player a plain sentence.
    Raw exception text can carry table and column names and database messages.
    """
    logger.error('Request failed: %s', e, exc_info=e)
    return SOMETHING_WENT_WRONG
