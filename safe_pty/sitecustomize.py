# Keep actual test outcomes, while suppressing asyncio slow-task diagnostics
# containing private runtime paths. No test or application logic is changed.
import logging
logging.getLogger('asyncio').setLevel(logging.ERROR)
