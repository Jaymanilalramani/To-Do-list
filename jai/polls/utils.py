# polls/utils.py
from datetime import date, timedelta
import logging
import re

logger = logging.getLogger(__name__)

def smart_parse_due_date(text):
    if not isinstance(text, str):
        return None
    text = text.lower()
    today = date.today()
    if 'today' in text:
        return today
    if 'tomorrow' in text:
        return today + timedelta(days=1)
    days = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
    for i, day in enumerate(days):
        if f'next {day}' in text:
            days_ahead = (i - today.weekday()) % 7
            if days_ahead == 0: days_ahead = 7
            return today + timedelta(days=days_ahead)
    match = re.search(r'in (\d+) days?', text)
    if match:
        try:
            return today + timedelta(days=int(match.group(1)))
        except (OverflowError, OSError):
            logger.warning("Ignoring out-of-range relative due date in %r", text)
            return None
    return None