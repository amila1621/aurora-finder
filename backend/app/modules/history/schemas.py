"""Response schemas for the `history` module's REST API.

Kept separate from `app.modules.dashboard.schemas` (owned by the backend agent) —
this module never imports/edits that router or those schemas, only the
`DashboardSnapshot` pydantic model itself for flattening on the write path.
"""

from datetime import datetime

from pydantic import BaseModel


class HistoryRangeQuery(BaseModel):
    from_ts: datetime
    to_ts: datetime
