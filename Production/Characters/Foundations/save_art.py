"""Skip byte-identical source texture writes; publish changes through a single atomic rename."""
from io import BytesIO
import os,tempfile
from pathlib import Path

def save_png(image,destination):
    destination=Path(destination);stream=BytesIO();image.save(stream,format='PNG',optimize=True);data=stream.getvalue()
    if destination.is_file() and destination.read_bytes()==data:return
    fd,name=tempfile.mkstemp(prefix='.'+destination.stem,suffix='.part',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as out:out.write(data)
        os.replace(name,destination)
    finally:
        Path(name).unlink(missing_ok=True)

