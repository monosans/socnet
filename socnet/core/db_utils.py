from __future__ import annotations

from typing import TYPE_CHECKING, cast

from django.db.models.functions import Extract

if TYPE_CHECKING:
    from django.db.models import QuerySet

    from socnet.core.models import TimestampedModel


def annotate_epoch_dates[T: TimestampedModel](qs: QuerySet[T]) -> QuerySet[T]:
    # The django-stubs plugin types annotations on a type variable as annotations on its
    # bound, so the cast keeps the caller's model instead of TimestampedModel.
    return cast(
        "QuerySet[T]",
        qs.annotate(
            date_created_epoch=Extract("date_created", "epoch"),
            date_updated_epoch=Extract("date_updated", "epoch"),
        ),
    )
