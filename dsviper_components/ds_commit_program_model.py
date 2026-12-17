from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from dsviper import (
    CommitOpcode,
    CommitOpcodeDocumentUpdate,
    CommitOpcodeSetUnion,
    CommitOpcodeSetSubtract,
    CommitOpcodeMapUnion,
    CommitOpcodeMapSubtract,
    CommitOpcodeMapUpdate,
    CommitOpcodeXArrayInsert,
    CommitOpcodeXArrayRemove,
    CommitOpcodeXArrayUpdate,
    DefinitionsConst,
)

_HEADERS = ["Attachment", "Concept", "Instance ID", "Opcode", "Path", "Position", "Before Position"]

_WITH_PATH = (CommitOpcodeDocumentUpdate, CommitOpcodeSetUnion, CommitOpcodeSetSubtract, CommitOpcodeMapUnion,
              CommitOpcodeMapSubtract, CommitOpcodeMapUpdate, CommitOpcodeXArrayInsert, CommitOpcodeXArrayRemove,
              CommitOpcodeXArrayUpdate)

_WITH_POSITION = (CommitOpcodeXArrayInsert, CommitOpcodeXArrayRemove, CommitOpcodeXArrayUpdate)


class DSCommitProgramModel(QAbstractTableModel):
    """The opcodes of a commit, one row each, formatted only when the view asks for a row.

    A commit can hold millions of opcodes: the model keeps the list the runtime returns and
    builds nothing per row ahead of time.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._definitions: DefinitionsConst | None = None
        self._opcodes: list[CommitOpcode] = []

    def reset(self, definitions: DefinitionsConst | None, opcodes: list[CommitOpcode]):
        self.beginResetModel()
        self._definitions = definitions
        self._opcodes = opcodes
        self.endResetModel()

    def clear(self):
        self.reset(None, [])

    def opcode_at(self, row: int) -> CommitOpcode | None:
        if 0 <= row < len(self._opcodes):
            return self._opcodes[row]
        return None

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._opcodes)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(_HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return _HEADERS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        opcode = self.opcode_at(index.row())
        if opcode is None or self._definitions is None:
            return None

        if role == Qt.ItemDataRole.DisplayRole:
            return self._text(opcode, index.column())

        if role == Qt.ItemDataRole.ToolTipRole and index.column() == 1:
            key = opcode.key()
            return self._definitions.check_attachment(key.attachment_runtime_id()).representation()

        return None

    def _text(self, opcode: CommitOpcode, column: int) -> str:
        key = opcode.key()
        if column == 0:
            return self._definitions.check_attachment(key.attachment_runtime_id()).type_name().name()
        if column == 1:
            return self._definitions.check_concept(key.concept_runtime_id()).representation()
        if column == 2:
            return key.instance_id().encoded()
        if column == 3:
            return opcode.type()
        if column == 4:
            return opcode.path().representation() if isinstance(opcode, _WITH_PATH) else "-"
        if column == 5:
            return opcode.position().encoded() if isinstance(opcode, _WITH_POSITION) else "-"
        if column == 6:
            return opcode.before_position().encoded() if isinstance(opcode, CommitOpcodeXArrayInsert) else "-"
        return ""
