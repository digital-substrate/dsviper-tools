from __future__ import annotations

from PySide6.QtCore import QDateTime
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QLabel

from .ui_ds_commit_program import Ui_DSCommitProgram
from .ds_commit_program_model import DSCommitProgramModel
from .ds_list_table_view import configure_list_table_view

from dsviper import (
    CommitStore,
    ValueCommitId,
    CommitHeader,
    CommitOpcodeDocumentSet,
    CommitOpcodeDocumentUpdate,
    CommitOpcodeSetUnion,
    CommitOpcodeSetSubtract,
    CommitOpcodeMapUnion,
    CommitOpcodeMapSubtract,
    CommitOpcodeMapUpdate,
    CommitOpcodeXArrayInsert,
    CommitOpcodeXArrayRemove,
    CommitOpcodeXArrayUpdate
)

from dsviper import Html, CommitOpcode
from .ds_commit_store_notifier import DSCommitStoreNotifier


class DSCommitProgram(QFrame, Ui_DSCommitProgram):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setupUi(self)

        self._store: CommitStore | None = None
        self._model = DSCommitProgramModel(self)
        configure_list_table_view(self.w_tree_widget)
        self.w_tree_widget.setModel(self._model)
        self._setup_connections()

    def set_store(self, store: CommitStore):
        self._store = store

    def _setup_connections(self):
        notifier = DSCommitStoreNotifier.instance()
        notifier.database_did_open.connect(self._store_database_did_open)
        notifier.database_did_close.connect(self._store_database_did_close)
        notifier.state_did_change.connect(self._store_state_did_change)

        self.w_tree_widget.selectionModel().currentChanged.connect(self._tree_current_changed)
        self.w_use_commit_state_trace_button.clicked.connect(self._use_eval_action_clicked)
        self.w_use_description_button.clicked.connect(self._use_description_clicked)

        self.w_commit_id_copy_button.clicked.connect(self._commit_id_copy_clicked)
        self.w_parent_id_copy_button.clicked.connect(self._parent_id_copy_clicked)
        self.w_target_id_copy_button.clicked.connect(self._target_id_copy_clicked)

    def _store_database_did_open(self):
        self._clear()
        self._configure()

    def _store_database_did_close(self):
        self._clear()
        self._configure()

    def _store_state_did_change(self):
        self._configure()

    def _tree_current_changed(self, current, previous):
        self._show_selected_row()

    def _use_eval_action_clicked(self):
        self._configure()

    def _use_description_clicked(self):
        self._show_selected_row()

    def _commit_id_copy_clicked(self):
        self._copy_identifier(self.w_commit_id_label)

    def _parent_id_copy_clicked(self):
        self._copy_identifier(self.w_parent_id_label)

    def _target_id_copy_clicked(self):
        self._copy_identifier(self.w_target_id_label)

    def _copy_identifier(self, label: QLabel):
        QGuiApplication.clipboard().setText(label.text())

    def _clear(self):
        self._model.clear()
        self._clear_value()

    def _configure(self):
        if not self._store.has_database():
            self._clear_header()
            self._reload_data([])
            return

        db = self._store.database()

        commit_id = self._store.state().commit_id()
        if not commit_id.is_valid():
            return

        commit = db.commit(commit_id)
        opcodes: list[CommitOpcode] = []
        if self.w_use_commit_state_trace_button.isChecked():
            opcodes = self._store.state().traced_opcodes()
        else:
            if commit.program():
                opcodes = commit.program().all_opcodes()

        self._configure_header(commit.header())
        self._reload_data(opcodes)

    def _repr_commit_id(self, commit_id: ValueCommitId):
        return commit_id.encoded() if commit_id.is_valid() else ""

    def _configure_header(self, header: CommitHeader):
        self.w_label_label.setText(header.label())
        timestamp = QDateTime.fromSecsSinceEpoch(int(header.timestamp()))
        self.w_date_label.setText(timestamp.toString())

        self.w_type_label.setText(str(header.commit_type()))
        self.w_target_id_label.setText(self._repr_commit_id(header.target_commit_id()))
        self.w_commit_id_label.setText(self._repr_commit_id(header.commit_id()))
        self.w_parent_id_label.setText(self._repr_commit_id(header.parent_commit_id()))

    def _clear_header(self):
        na = "-"
        self.w_label_label.clear()
        self.w_date_label.setText(na)
        self.w_type_label.setText(na)
        self.w_target_id_label.setText(na)
        self.w_commit_id_label.setText(na)
        self.w_parent_id_label.setText(na)

    def _reload_data(self, opcodes: list[CommitOpcode]):
        selection_model = self.w_tree_widget.selectionModel()
        selection_model.blockSignals(True)
        if self._store.has_database():
            self._model.reset(self._store.database().definitions(), opcodes)
        else:
            self._model.clear()
        selection_model.blockSignals(False)

        if self._model.rowCount() > 0:
            self.w_tree_widget.setCurrentIndex(self._model.index(0, 0))
        else:
            self._clear_value()

    def _show_selected_row(self):
        opcode = self._model.opcode_at(self.w_tree_widget.currentIndex().row())
        if opcode is None:
            self._clear_value()
            return

        value = None
        if isinstance(opcode, CommitOpcodeDocumentSet):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeDocumentUpdate):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeSetUnion):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeSetSubtract):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeMapUnion):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeMapSubtract):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeMapUpdate):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeSetSubtract):
            value = opcode.value()
        elif isinstance(opcode, CommitOpcodeXArrayUpdate):
            value = opcode.value()

        if value:
            use_description = self.w_use_description_button.isChecked()
            content = Html.value(value, use_description=use_description)
            self._set_value(content)
        else:
            self._clear_value()

    def _clear_value(self):
        self._set_value("")

    def _set_value(self, content: str):
        document = Html.document("Value Representation", Html.style(), Html.body(content))
        self.w_text_edit.setHtml(document)
