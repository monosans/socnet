from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from typing import TYPE_CHECKING, override

from django.core.files.base import ContentFile
from django.db.models import CharField, DateTimeField, ImageField, TextField
from django.db.models.fields.files import ImageFieldFile
from django.utils import timezone
lazy from PIL import Image, ImageOps

from socnet.core import decorators
from socnet_rs import normalize_str

if TYPE_CHECKING:
    from typing import Any, Literal, Unpack

    from _typeshed import StrPath
    from django.core.files.base import File
    from django.db.models import Field, Model
    from django.db.models.fields import FieldInitKwargs
    from django.db.models.fields.files import _UploadToCallable
    from django_stubs_ext import StrOrPromise


def create_normalized_str_field[T: Field[Any, Any]](field: type[T]) -> type[T]:
    return type(
        f"Normalized{field.__name__}",
        (field,),
        {"clean": decorators.process_returned_value(normalize_str)(field.clean)},
    )


NormalizedCharField = create_normalized_str_field(CharField)
NormalizedTextField = create_normalized_str_field(TextField)


class NullAutoNowDateTimeField(DateTimeField[str | datetime | date | None, datetime | None]):
    def __init__(
        self,
        verbose_name: StrOrPromise | None = None,
        *,
        auto_now: Literal[True] = True,
        null: Literal[True] = True,
        **kwargs: Unpack[FieldInitKwargs],
    ) -> None:
        super().__init__(verbose_name, auto_now=auto_now, null=null, **kwargs)

    @override
    def pre_save(self, model_instance: Model, add: bool) -> Any:
        value = None if add else timezone.now()
        setattr(model_instance, self.attname, value)
        return value


class WebpImageFieldFile(ImageFieldFile):
    @override
    def save(self, name: str, content: File[bytes], save: bool = True) -> None:
        if content.file is None:
            return super().save(name, content, save)

        content.file.seek(0)
        image = ImageOps.exif_transpose(Image.open(content.file))

        if max_size := getattr(self.field, "max_size", None):
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

        with BytesIO() as buffer:
            image.save(buffer, "WEBP")
            webp_data = buffer.getvalue()

        webp_file = ContentFile(webp_data)
        return super().save(name, webp_file, save)


class WebpImageField(ImageField):
    attr_class = WebpImageFieldFile

    def __init__(
        self,
        verbose_name: StrOrPromise | None = None,
        *,
        upload_to: StrPath | _UploadToCallable[Any] = "",
        max_size: int | None = None,
        **kwargs: Unpack[FieldInitKwargs],
    ) -> None:
        self.max_size = max_size
        super().__init__(verbose_name, upload_to=upload_to, **kwargs)
