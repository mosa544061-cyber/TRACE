"""Android Scoped Storage (SAF) & Runtime Permissions bridge via pyjnius.
Falls back cleanly on desktop/CLI environments without Kivy or Android.
"""
from __future__ import annotations
from pathlib import Path
from typing import Callable, Dict, Iterator, List

try:
    from kivy.utils import platform as _kivy_platform
except Exception:
    _kivy_platform = "linux"

IS_ANDROID = _kivy_platform == "android"
_PICK_REQUEST_CODE = 7419
_active_callback: Callable[[List[str]], None] | None = None
_bound_result = False


def request_storage_permissions(on_done: Callable[[bool], None] | None = None) -> None:
    """Request minimal read permissions matching the device's Android API level."""
    if not IS_ANDROID:
        if on_done:
            on_done(True)
        return

    from android.permissions import Permission, request_permissions
    from jnius import autoclass

    sdk_int = autoclass("android.os.Build$VERSION").SDK_INT
    if sdk_int >= 33:
        perms = [
            Permission.READ_MEDIA_IMAGES,
            Permission.READ_MEDIA_VIDEO,
            Permission.READ_MEDIA_AUDIO,
        ]
    else:
        perms = [Permission.READ_EXTERNAL_STORAGE]

    def _cb(_permissions, grants):
        if on_done:
            on_done(bool(grants) and all(grants))

    request_permissions(perms, _cb)


def _on_activity_result(request_code: int, result_code: int, intent) -> None:
    global _active_callback
    if request_code != _PICK_REQUEST_CODE or _active_callback is None:
        return

    cb = _active_callback
    _active_callback = None

    from jnius import autoclass
    Activity = autoclass("android.app.Activity")
    if result_code != Activity.RESULT_OK or intent is None:
        cb([])
        return

    uris: List[str] = []
    clip = intent.getClipData()
    if clip is not None:
        for i in range(clip.getItemCount()):
            uri = clip.getItemAt(i).getUri()
            if uri is not None:
                uris.append(uri.toString())
    else:
        uri = intent.getData()
        if uri is not None:
            uris.append(uri.toString())
    cb(uris)


def open_document_picker(multiple: bool, callback: Callable[[List[str]], None]) -> None:
    """Open official Android Storage Access Framework document picker (read-only)."""
    if not IS_ANDROID:
        try:
            from plyer import filechooser
            filechooser.open_file(multiple=multiple, on_selection=lambda sel: callback(list(sel or [])))
        except Exception:
            callback([])
        return

    global _active_callback, _bound_result
    from android import activity
    from jnius import autoclass

    if not _bound_result:
        activity.bind(on_activity_result=_on_activity_result)
        _bound_result = True

    _active_callback = callback

    Intent = autoclass("android.content.Intent")
    PythonActivity = autoclass("org.kivy.android.PythonActivity")

    intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    intent.setType("*/*")
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    if multiple:
        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, True)

    PythonActivity.mActivity.startActivityForResult(intent, _PICK_REQUEST_CODE)


def open_folder_picker(callback: Callable[[List[str]], None]) -> None:
    """Open folder picker on desktop or SAF multi-document picker on Android."""
    if not IS_ANDROID:
        try:
            from plyer import filechooser
            filechooser.choose_dir(on_selection=lambda sel: callback(list(sel or [])))
        except Exception:
            callback([])
        return
    # Android Scoped Storage restricts raw directory traversal; use multi-document SAF
    open_document_picker(multiple=True, callback=callback)


def get_file_metadata(target: str) -> Dict[str, object]:
    """Read filename, path, size, and mtime for Android content:// URI or filesystem path."""
    if IS_ANDROID and target.startswith("content://"):
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Uri = autoclass("android.net.Uri")
        OpenableColumns = autoclass("android.provider.OpenableColumns")

        resolver = PythonActivity.mActivity.getContentResolver()
        uri = Uri.parse(target)
        cursor = resolver.query(uri, None, None, None, None)
        name = "unknown_file"
        size = 0
        if cursor is not None:
            try:
                if cursor.moveToFirst():
                    idx_name = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    idx_size = cursor.getColumnIndex(OpenableColumns.SIZE)
                    if idx_name >= 0:
                        name = str(cursor.getString(idx_name) or name)
                    if idx_size >= 0 and not cursor.isNull(idx_size):
                        size = int(cursor.getLong(idx_size))
            finally:
                cursor.close()
        return {"name": name, "path": target, "size": size, "last_modified": 0.0}

    p = Path(target)
    st = p.stat()
    return {"name": p.name, "path": str(p), "size": int(st.st_size), "last_modified": float(st.st_mtime)}


def iter_file_chunks(target: str, chunk_size: int = 2 * 1024 * 1024) -> Iterator[bytes]:
    """Stream bytes in bounded chunks from Android content:// URI or local file."""
    if IS_ANDROID and target.startswith("content://"):
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Uri = autoclass("android.net.Uri")

        resolver = PythonActivity.mActivity.getContentResolver()
        uri = Uri.parse(target)
        stream = resolver.openInputStream(uri)
        if stream is None:
            raise PermissionError("Cannot open selected Android document stream.")
        buf = bytearray(min(chunk_size, 1024 * 1024))
        try:
            while True:
                n = stream.read(buf)
                if n is None or n <= 0:
                    break
                yield bytes(buf[:n])
        finally:
            stream.close()
        return

    with Path(target).open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            yield chunk


def get_reports_directory(fallback_dir: str | Path) -> Path:
    """Return Scoped-Storage-safe directory for saving JSON and PDF reports."""
    if IS_ANDROID:
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ext_dir = PythonActivity.mActivity.getExternalFilesDir(None)
            if ext_dir is not None:
                out = Path(str(ext_dir.getAbsolutePath())) / "TRACE_Reports"
                out.mkdir(parents=True, exist_ok=True)
                return out
        except Exception:
            pass
    out = Path(fallback_dir) / "TRACE_Reports"
    out.mkdir(parents=True, exist_ok=True)
    return out
