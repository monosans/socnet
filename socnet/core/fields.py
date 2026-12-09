from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from typing import TYPE_CHECKING, Any, TypeVar, overload, override

from django.core.files.base import ContentFile
from django.db.models import CharField, DateTimeField, ImageField, TextField
from django.db.models.fields.files import ImageFieldFile
from django.utils import timezone
lazy from PIL import Image, ImageOps

from socnet_rs import normalize_str

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from typing import Literal, Unpack

    from _typeshed import StrPath
    from django.core.files.base import File
    from django.core.files.storage import Storage
    from django.db.models import Model
    from django.db.models.expressions import Expression
    from django.db.models.fields import NOT_PROVIDED, FieldInitKwargs
    from django_stubs_ext import StrOrPromise

_ST_Char_contra = TypeVar("_ST_Char_contra", contravariant=True, default=str | int)
_GT_Char_co = TypeVar("_GT_Char_co", covariant=True, default=str)
_ST_Text_contra = TypeVar("_ST_Text_contra", contravariant=True, default=str)
_GT_Text_co = TypeVar("_GT_Text_co", covariant=True, default=str)
_ST_Image_contra = TypeVar("_ST_Image_contra", contravariant=True, default=Any)
_GT_Image_co = TypeVar("_GT_Image_co", covariant=True, default=str)


class NormalizedCharField(CharField[_ST_Char_contra, _GT_Char_co]):
    @override
    def clean(self, value: Any, model_instance: Model | None) -> str:
        return normalize_str(super().clean(value, model_instance))


class NormalizedTextField(TextField[_ST_Text_contra, _GT_Text_co]):
    @override
    def clean(self, value: Any, model_instance: Model | None) -> str:
        return normalize_str(super().clean(value, model_instance))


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
    def pre_save(self, model_instance: Model, add: bool) -> datetime | None:
        value = None if add else timezone.now()
        setattr(model_instance, self.attname, value)
        return value


class WebpImageFieldFile(ImageFieldFile):
    field: WebpImageField

    @override
    def save(self, name: str, content: File[bytes], save: bool = True) -> None:
        if content.file is None:
            return super().save(name, content, save)

        content.file.seek(0)
        image = ImageOps.exif_transpose(Image.open(content.file))

        if max_size := self.field.max_size:
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

        with BytesIO() as buffer:
            image.save(buffer, "WEBP")
            webp_data = buffer.getvalue()

        webp_file = ContentFile(webp_data)
        return super().save(name, webp_file, save)


class WebpImageField(ImageField[_ST_Image_contra, _GT_Image_co]):
    attr_class = WebpImageFieldFile
    max_size: int | None

    @overload
    def __init__(
        self,
        verbose_name: StrOrPromise | None = None,
        name: str | None = None,
        width_field: str | None = None,
        height_field: str | None = None,
        *,
        max_size: int | None = None,
        upload_to: StrPath | Callable[[Any, str], StrPath] = "",
        storage: Storage | Callable[[], Storage] | None = None,
        null: Literal[False] = False,
        max_length: int | None = 100,
        db_default: type[NOT_PROVIDED] | Expression | str = ...,
        **kwargs: Unpack[FieldInitKwargs],
    ) -> None: ...
    @overload
    def __init__(
        self: WebpImageField[Any | None, str | None],
        verbose_name: StrOrPromise | None = None,
        name: str | None = None,
        width_field: str | None = None,
        height_field: str | None = None,
        *,
        max_size: int | None = None,
        upload_to: StrPath | Callable[[Any, str], StrPath] = "",
        storage: Storage | Callable[[], Storage] | None = None,
        null: Literal[True],
        max_length: int | None = 100,
        db_default: type[NOT_PROVIDED] | Expression | str = ...,
        **kwargs: Unpack[FieldInitKwargs],
    ) -> None: ...
    def __init__(self, *args: Any, max_size: int | None = None, **kwargs: Any) -> None:
        self.max_size = max_size
        super().__init__(*args, **kwargs)

    @override
    def deconstruct(self) -> tuple[str, str, Sequence[Any], dict[str, Any]]:
        name, path, args, kwargs = super().deconstruct()
        if self.max_size is not None:
            kwargs["max_size"] = self.max_size
        return name, path, args, kwargs
