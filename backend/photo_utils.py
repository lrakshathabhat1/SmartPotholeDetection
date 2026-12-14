from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
from io import BytesIO
import hashlib

from PIL import Image, ExifTags, ImageOps, UnidentifiedImageError


MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp")
}


def _convert_gps_value(value):
    """Convert an EXIF GPS degrees/minutes/seconds value to decimal."""
    degrees = float(value[0])
    minutes = float(value[1])
    seconds = float(value[2])

    return degrees + (minutes / 60) + (seconds / 3600)




def extract_exif_metadata(image):
    """Extract capture time and GPS coordinates from image EXIF."""
    metadata = {
        "latitude": None,
        "longitude": None,
        "captured_at": None
    }

    try:
        exif = image.getexif()

        if not exif:
            return metadata

        # Read capture timestamp.
        capture_time = (
            exif.get(36867)  # DateTimeOriginal
            or exif.get(36868)  # DateTimeDigitized
            or exif.get(306)  # DateTime
        )

        if capture_time:
            try:
                parsed_time = datetime.strptime(
                    str(capture_time),
                    "%Y:%m:%d %H:%M:%S"
                )
                metadata["captured_at"] = parsed_time.isoformat()
            except (ValueError, TypeError):
                pass

        # Explicitly retrieve the GPS IFD.
        gps_data = exif.get_ifd(34853)

        if not gps_data:
            return metadata

        latitude = gps_data.get(2)
        latitude_ref = gps_data.get(1)
        longitude = gps_data.get(4)
        longitude_ref = gps_data.get(3)

        if not all((
            latitude,
            latitude_ref,
            longitude,
            longitude_ref
        )):
            return metadata

        latitude = _convert_gps_value(latitude)
        longitude = _convert_gps_value(longitude)

        if str(latitude_ref).upper() == "S":
            latitude = -latitude

        if str(longitude_ref).upper() == "W":
            longitude = -longitude

        if (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            metadata["latitude"] = latitude
            metadata["longitude"] = longitude

    except Exception:
        # Missing or malformed metadata is treated as unavailable.
        pass

    return metadata



def process_uploaded_photo(file_storage, storage_directory):
    """
    Validate an uploaded image and save it using a random filename.

    Returns image metadata and the stored filename.
    Raises ValueError for invalid images.
    """

    if file_storage is None:
        raise ValueError("Please select a photo.")

    image_bytes = file_storage.read(MAX_IMAGE_BYTES + 1)

    if not image_bytes:
        raise ValueError("The uploaded file is empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Photo must be 8 MB or smaller.")

    try:
        with Image.open(BytesIO(image_bytes)) as check_image:
            image_format = check_image.format

            if image_format not in ALLOWED_FORMATS:
                raise ValueError(
                    "Only JPEG, PNG and WebP photos are supported."
                )

            if (
                check_image.width <= 0
                or check_image.height <= 0
                or check_image.width * check_image.height > MAX_IMAGE_PIXELS
            ):
                raise ValueError("The image dimensions are too large.")

            exif_metadata = extract_exif_metadata(check_image)

            check_image.verify()

        with Image.open(BytesIO(image_bytes)) as image:
            image.load()

            image = ImageOps.exif_transpose(image)

            if image_format == "JPEG":
                image = image.convert("RGB")
            elif image_format == "PNG":
                if image.mode not in ("RGB", "RGBA"):
                    image = image.convert("RGBA")
            elif image_format == "WEBP":
                if image.mode not in ("RGB", "RGBA"):
                    image = image.convert("RGBA")

            extension, mime_type = ALLOWED_FORMATS[image_format]

            stored_filename = f"{uuid4().hex}.{extension}"

            storage_directory = Path(storage_directory).resolve()
            storage_directory.mkdir(parents=True, exist_ok=True)

            destination = storage_directory / stored_filename

            image.save(
                destination,
                format=image_format,
                optimize=True
            )

    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("The uploaded file is not a valid supported image.")
    except Exception:
        raise ValueError("The image could not be processed.")

    return {
        "stored_filename": stored_filename,
        "mime_type": mime_type,
        "file_size": destination.stat().st_size,
        "sha256_hash": hashlib.sha256(image_bytes).hexdigest(),
        "original_filename": Path(
            file_storage.filename or "photo"
        ).name[:255],
        "capture_latitude": exif_metadata["latitude"],
        "capture_longitude": exif_metadata["longitude"],
        "captured_at": exif_metadata["captured_at"]
    }
