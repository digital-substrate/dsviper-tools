from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from dsviper import AttachmentGetting, KeyNamer, ValueKey

_HEADERS = ["Key Instance ID", "Name"]


class DSKeyListModel(QAbstractTableModel):
    """Keys, one row each: the instance id and the name, read only when the view paints the row.

    A concept can hold hundreds of thousands of keys: the model keeps the list and builds
    nothing per row ahead of time. The name costs a read in the database (KeyNamer), so it
    is read for the painted rows only.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._keys: list[ValueKey] = []
        self._attachment_getting: AttachmentGetting | None = None
        self._key_namer: KeyNamer | None = None

    def reset(self, keys: list[ValueKey], attachment_getting: AttachmentGetting | None, key_namer: KeyNamer | None):
        self.beginResetModel()
        self._keys = keys
        self._attachment_getting = attachment_getting
        self._key_namer = key_namer
        self.endResetModel()

    def clear(self):
        self.reset([], None, None)

    def keys(self) -> list[ValueKey]:
        return self._keys

    def key_at(self, row: int) -> ValueKey | None:
        if 0 <= row < len(self._keys):
            return self._keys[row]
        return None

    def row_of(self, key: ValueKey) -> int:
        try:
            return self._keys.index(key)
        except ValueError:
            return -1

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._keys)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(_HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return _HEADERS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        key = self.key_at(index.row())
        if key is None:
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            if index.column() == 0:
                return key.instance_id().encoded()
            return self._name(key)

        if role == Qt.ItemDataRole.ToolTipRole and index.column() == 0:
            return key.detail_type_representation()

        return None

    def _name(self, key: ValueKey) -> str:
        if self._key_namer is not None and self._attachment_getting is not None:
            if name := self._key_namer.smart_name(key, self._attachment_getting):
                return name
        return "-"
