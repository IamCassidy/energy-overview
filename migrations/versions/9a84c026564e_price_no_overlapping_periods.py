"""price: no overlapping periods

Revision ID: 9a84c026564e
Revises: c687dd9d3ce6
Create Date: 2027-01-01 12:22:39.257900

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9a84c026564e'
down_revision: Union[str, Sequence[str], None] = 'c687dd9d3ce6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
        """
        ALTER TABLE price
        ADD CONSTRAINT ex_price_no_overlap
        EXCLUDE USING gist (kind WITH =, daterange(valid_from, valid_to, '[]') WITH &&)
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("ALTER TABLE price DROP CONSTRAINT ex_price_no_overlap")
